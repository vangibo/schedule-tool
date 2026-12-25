from datetime import timedelta
from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Max
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.services import is_user_approved
from gyms.models import CoachVacation, Gym, GymMembership
from gyms.tenancy import get_default_gym_for_user, render_for_gym as render
from .models import DAY_CHOICES, TIME_TO_ROW_ORDER, ClassTemplate, GymClass, ScheduleAuditLog
from .services import (
    TIME_ROWS,
    claim_position,
    get_coach_vacation_on_date,
    get_past_weeks,
    get_vacation_user_ids_by_date,
    reclaim_unclaimed_releases,
    release_position,
    sync_rolling_window,
    toggle_open_to_release,
)


def approved_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        gym = getattr(request, 'gym', None)
        membership = getattr(request, 'gym_membership', None)
        is_explicit_workspace = request.path.startswith('/g/')

        if not is_explicit_workspace and (gym is None or membership is None):
            gym, membership = get_default_gym_for_user(request.user)
            request.gym = gym
            request.gym_membership = membership

        if gym is None and request.user.is_superuser and not is_explicit_workspace:
            return redirect('platform_dashboard:overview')

        if gym is None or membership is None or not membership.is_active_member:
            if is_explicit_workspace:
                return HttpResponseForbidden('You do not have access to this gym workspace.')
            if not is_user_approved(request.user):
                logout(request)
                messages.error(request, 'Your account is pending approval by your gym administrator.')
                return redirect('accounts:login')
            return HttpResponseForbidden('You do not have an active gym membership.')

        if gym.status != Gym.STATUS_ACTIVE:
            return HttpResponseForbidden('This gym workspace is currently suspended or inactive.')

        kwargs.pop('gym_slug', None)
        return view_func(request, *args, **kwargs)

    return _wrapped


def _format_week_range_with_year(week_start):
    sunday = week_start + timedelta(days=6)
    if week_start.month == sunday.month:
        return f'{week_start.strftime("%b")} {week_start.day} \u2013 {sunday.day}, {sunday.year}'
    return f'{week_start.strftime("%b")} {week_start.day} \u2013 {sunday.strftime("%b")} {sunday.day}, {sunday.year}'


def _build_base_context(request):
    gym = request.gym
    membership = request.gym_membership
    weeks = sync_rolling_window(gym=gym)
    selected_week_key = request.GET.get('week') or weeks[0]['week_key']
    selected_week = next((w for w in weeks if w['week_key'] == selected_week_key), weeks[0])

    active_mondays = {w['week_start'] for w in weeks}
    all_classes = GymClass.objects.filter(gym=gym).select_related('coach_1__profile', 'coach_2__profile')
    upcoming_classes = [c for c in all_classes if c.week_start in active_mondays]

    for idx, w in enumerate(weeks):
        w_classes = [c for c in upcoming_classes if c.week_start == w['week_start']]
        w['open_count'] = sum(c.available_positions_count for c in w_classes)
        if idx == 0:
            w['short_pill_label'] = 'This week'
        elif idx == 1:
            w['short_pill_label'] = 'Next week'
        else:
            w['short_pill_label'] = f'{w["week_start"].strftime("%b")} {w["week_start"].day}'

    week_keys = [w['week_key'] for w in weeks]
    cur_idx = week_keys.index(selected_week['week_key']) if selected_week['week_key'] in week_keys else 0
    prev_week_key = week_keys[cur_idx - 1] if cur_idx > 0 else None
    next_week_key = week_keys[cur_idx + 1] if cur_idx < len(week_keys) - 1 else None
    selected_week_range_with_year = _format_week_range_with_year(selected_week['week_start'])

    is_owner = bool(membership and membership.is_gym_admin)
    total_open_all_weeks = sum(c.available_positions_count for c in upcoming_classes)
    my_count = sum(
        1
        for c in upcoming_classes
        if c.week_start == selected_week['week_start']
        and (c.coach_1_id == request.user.id or c.coach_2_id == request.user.id)
    )

    latest_update = all_classes.aggregate(latest=Max('updated_at'))['latest']
    db_version = latest_update.isoformat() if latest_update else '0'

    return {
        'current_gym': gym,
        'current_membership': membership,
        'weeks': weeks,
        'selected_week': selected_week,
        'selected_week_key': selected_week['week_key'],
        'selected_week_range_with_year': selected_week_range_with_year,
        'prev_week_key': prev_week_key,
        'next_week_key': next_week_key,
        'is_owner': is_owner,
        'enable_spotter_ai': getattr(settings, 'ENABLE_SPOTTER_AI', False),
        'total_open_all_weeks': total_open_all_weeks,
        'my_count': my_count,
        'all_classes': upcoming_classes,
        'all_classes_with_past': all_classes,
        'db_version': db_version,
    }


def _build_weekly_timetable_rows(week_classes, status_filter='all'):
    class_map = {}
    for cls in week_classes:
        if status_filter == 'needs-coverage' and cls.status == 'green':
            continue
        if status_filter in ('green', 'yellow', 'red') and cls.status != status_filter:
            continue
        norm_time = ' '.join((cls.time_label or '').strip().lower().split())
        if norm_time == '7:30 am' and cls.day_of_week >= 5:
            ro = 1
        else:
            ro = TIME_TO_ROW_ORDER.get(norm_time, cls.row_order)
        class_map.setdefault((ro, cls.day_of_week), []).append(cls)

    rows = []
    for row_def in TIME_ROWS:
        ro = row_def['row_order']
        rows.append(
            {
                'weekday_time': row_def['weekday_time'] or '—',
                'sat_time': row_def['sat_time'] or '—',
                'sun_time': row_def['sun_time'] or '—',
                'mon_fri': [class_map.get((ro, dow), []) for dow in range(5)],
                'saturday': class_map.get((ro, 5), []),
                'weekdays': [class_map.get((ro, dow), []) for dow in range(6)],
                'sunday': class_map.get((ro, 6), []),
            }
        )
    return rows


def _render_my_classes(request, ctx):
    from .services import _parse_start_time

    def _my_sort_key(cls_obj):
        parsed = _parse_start_time(cls_obj.time_label)
        return (cls_obj.date, parsed.hour if parsed else 23, parsed.minute if parsed else 59, cls_obj.row_order, cls_obj.time_label)

    week_scope = request.GET.get('scope', 'selected')
    all_classes = ctx['all_classes']

    if week_scope == 'selected':
        scoped = [c for c in all_classes if c.week_start == ctx['selected_week']['week_start']]
    else:
        scoped = list(all_classes)

    my_classes = sorted(
        [c for c in scoped if c.coach_1_id == request.user.id or c.coach_2_id == request.user.id],
        key=_my_sort_key,
    )

    day_groups = []
    weeks_to_show = [ctx['selected_week']] if week_scope == 'selected' else ctx['weeks']
    for week in weeks_to_show:
        for day_obj in week['days']:
            day_classes = [c for c in my_classes if c.date == day_obj['date']]
            if day_classes:
                day_groups.append(
                    {
                        'date': day_obj['date'],
                        'label': day_obj['full_label'],
                        'classes': day_classes,
                    }
                )

    today_date = timezone.localdate()
    mobile_week_days = []
    default_mobile_day_index = 0
    for idx, day_obj in enumerate(ctx['selected_week']['days']):
        d_classes = [c for c in my_classes if c.date == day_obj['date']]
        if day_obj['date'] == today_date:
            default_mobile_day_index = idx
        mobile_week_days.append(
            {
                'index': idx,
                'date': day_obj['date'],
                'day_letter': day_obj['date'].strftime('%a')[0],
                'day_num': day_obj['date'].day,
                'full_label': day_obj['full_label'],
                'classes': d_classes,
                'has_classes': bool(d_classes),
                'is_today': day_obj['date'] == today_date,
            }
        )

    week_keys = [w['week_key'] for w in ctx['weeks']]
    cur_idx = week_keys.index(ctx['selected_week_key']) if ctx['selected_week_key'] in week_keys else 0
    prev_week_key = week_keys[cur_idx - 1] if cur_idx > 0 else None
    next_week_key = week_keys[cur_idx + 1] if cur_idx < len(week_keys) - 1 else None

    ctx.update(
        {
            'active_view': 'my_schedule',
            'week_scope': week_scope,
            'day_groups': day_groups,
            'mobile_week_days': mobile_week_days,
            'default_mobile_day_index': default_mobile_day_index,
            'prev_week_key': prev_week_key,
            'next_week_key': next_week_key,
        }
    )
    return render(request, 'schedule/my_schedule.html', ctx)


def _render_owner_home(request, ctx):
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

    gym = request.gym
    config = getattr(gym, 'configuration', None)
    tz_name = config.timezone if config and config.timezone else 'America/Los_Angeles'
    try:
        tz = ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        tz = timezone.get_current_timezone()

    local_now = timezone.now().astimezone(tz)
    if local_now.hour < 12:
        greeting_prefix = 'Good morning'
    elif local_now.hour < 17:
        greeting_prefix = 'Good afternoon'
    else:
        greeting_prefix = 'Good evening'

    first_name = (
        request.user.first_name
        or (ctx['current_membership'].display_name if ctx['current_membership'] else '')
        or request.user.username
    )
    today_display = local_now.strftime('%A, %B ') + str(local_now.day)

    from .services import _parse_start_time

    def _time_sort_key(cls_obj):
        parsed = _parse_start_time(cls_obj.time_label)
        return (cls_obj.date, parsed.hour if parsed else 23, parsed.minute if parsed else 59, cls_obj.row_order, cls_obj.time_label)

    selected_week = ctx['selected_week']
    week_classes = sorted(
        [c for c in ctx['all_classes'] if c.week_start == selected_week['week_start']],
        key=_time_sort_key,
    )

    covered_count = sum(1 for c in week_classes if c.is_fully_staffed)
    needs_coach_count = sum(1 for c in week_classes if c.needs_coach)
    looking_for_sub_count = len(week_classes) - covered_count - needs_coach_count

    my_week_classes = [
        c for c in week_classes if c.coach_1_id == request.user.id or c.coach_2_id == request.user.id
    ]
    local_today = local_now.date()
    week_dates = [d['date'] for d in selected_week['days']]
    default_day_select = (local_today if local_today in week_dates else week_dates[0]).isoformat()
    day_columns = []
    for day_obj in selected_week['days']:
        d_classes = [c for c in week_classes if c.date == day_obj['date']]
        d_my_classes = sorted(
            [c for c in my_week_classes if c.date == day_obj['date']],
            key=_time_sort_key,
        )
        day_columns.append(
            {
                'day': day_obj,
                'hours': '7:30 AM – 11 AM' if day_obj['day_of_week'] == 5 else ('7:30 AM – 11:30 AM' if day_obj['day_of_week'] == 6 else '5:30 AM – 6:30 PM'),
                'classes': d_classes,
                'my_classes': d_my_classes,
                'is_today': day_obj['date'] == local_today,
            }
        )

    next_week = ctx['weeks'][1] if len(ctx['weeks']) > 1 else selected_week
    gym_coaches = list(
        GymMembership.objects.select_related('user')
        .filter(gym=gym, status=GymMembership.STATUS_ACTIVE)
        .order_by('user__first_name', 'user__username')
    )
    default_required_coaches = config.default_coaches_per_class if config else 2

    ctx.update(
        {
            'active_view': 'owner_home',
            'greeting_prefix': greeting_prefix,
            'greeting_name': first_name,
            'today_display': today_display,
            'total_week_classes': len(week_classes),
            'covered_count': covered_count,
            'needs_coach_count': needs_coach_count,
            'looking_for_sub_count': looking_for_sub_count,
            'day_columns': day_columns,
            'my_week_classes': my_week_classes,
            'next_week': next_week,
            'gym_coaches': gym_coaches,
            'default_required_coaches': default_required_coaches,
            'default_class_date': default_day_select,
        }
    )
    return render(request, 'schedule/owner_home.html', ctx)


@login_required
@approved_required
def owner_home_view(request, gym_slug=None):
    ctx = _build_base_context(request)
    if not ctx['is_owner']:
        return redirect('schedule:my_schedule')
    return _render_owner_home(request, ctx)


@login_required
@approved_required
def owner_add_class_check_view(request, gym_slug=None):
    from datetime import date as date_cls
    from .services import evaluate_new_class_proposal

    membership = getattr(request, 'gym_membership', None)
    if membership is None or not membership.is_gym_admin:
        return JsonResponse({'ok': False, 'error': 'Gym Administrator access required.'}, status=403)

    raw_date = (request.GET.get('date') or '').strip()
    raw_time = (request.GET.get('start_time') or '').strip()
    raw_dur = (request.GET.get('duration') or '45').strip()
    c1 = (request.GET.get('coach_1') or '').strip()
    c2 = (request.GET.get('coach_2') or '').strip()

    try:
        target_date = date_cls.fromisoformat(raw_date)
    except ValueError:
        return JsonResponse({'ok': False, 'error': 'Please select a valid date.'}, status=400)

    result = evaluate_new_class_proposal(
        request.gym,
        target_date,
        raw_time,
        raw_dur,
        coach_1_id=c1 or None,
        coach_2_id=c2 or None,
    )
    return JsonResponse({'ok': True, **result})


@login_required
@approved_required
@require_POST
def owner_add_class_view(request, gym_slug=None):
    from datetime import date as date_cls
    from .services import evaluate_new_class_proposal

    membership = getattr(request, 'gym_membership', None)
    if membership is None or not membership.is_gym_admin:
        return JsonResponse({'ok': False, 'error': 'Gym Administrator access required.'}, status=403)

    raw_date = (request.POST.get('date') or '').strip()
    raw_time = (request.POST.get('start_time') or '').strip()
    raw_dur = (request.POST.get('duration') or '45').strip()
    class_name = (request.POST.get('class_name') or '').strip()[:80]
    c1_raw = (request.POST.get('coach_1') or '').strip()
    c2_raw = (request.POST.get('coach_2') or '').strip()
    req_raw = (request.POST.get('required_coaches') or '').strip()
    scope = (request.POST.get('scope') or 'this_week').strip()
    if scope not in ('this_week', 'all_future'):
        scope = 'this_week'
    default_req = request.gym.configuration.default_coaches_per_class if getattr(request.gym, 'configuration', None) else 2
    req_coaches = 1 if req_raw == '1' else (2 if req_raw == '2' else default_req)

    try:
        target_date = date_cls.fromisoformat(raw_date)
    except ValueError:
        return JsonResponse({'ok': False, 'error': 'Please select a valid class date.'}, status=400)

    def _row_order_for_label(label_str):
        norm = ' '.join((label_str or '').strip().lower().split())
        if norm in TIME_TO_ROW_ORDER:
            return TIME_TO_ROW_ORDER[norm]
        from .services import _parse_start_time
        parsed = _parse_start_time(label_str)
        if not parsed:
            return 1
        mins = parsed.hour * 60 + parsed.minute
        if mins < 6 * 60:
            return 1
        if mins < 7 * 60:
            return 2
        if mins < 9 * 60:
            return 3
        if mins < 11 * 60:
            return 4
        if mins < 12 * 60:
            return 5
        if mins < 16 * 60:
            return 6
        if mins < 17 * 60 + 30:
            return 7
        if mins < 18 * 60 + 30:
            return 8
        return 9

    with transaction.atomic():
        result = evaluate_new_class_proposal(
            request.gym,
            target_date,
            raw_time,
            raw_dur,
            coach_1_id=c1_raw or None,
            coach_2_id=c2_raw or None,
        )
        if not result['ok_to_save']:
            return JsonResponse(
                {'ok': False, 'error': ' '.join(result['errors']) or 'Scheduling conflict detected.', **result},
                status=400,
            )

        c1 = User.objects.filter(pk=int(c1_raw)).first() if c1_raw.isdigit() else None
        c2 = User.objects.filter(pk=int(c2_raw)).first() if c2_raw.isdigit() else None
        if req_coaches == 1 and c1 is None and c2 is not None:
            c1, c2 = c2, None

        row_order = _row_order_for_label(result['time_label'])
        tpl = None
        if scope == 'all_future':
            slug_base = f'd{target_date.weekday()}-{result["time_label"].lower().replace(":", "").replace(" ", "")}'[:40]
            tpl, _ = ClassTemplate.objects.update_or_create(
                gym=request.gym,
                slug=slug_base,
                defaults={
                    'day_of_week': target_date.weekday(),
                    'row_order': row_order,
                    'time_label': result['time_label'],
                    'class_name': class_name,
                    'default_coach_1': c1,
                    'default_coach_2': c2,
                    'required_coaches': req_coaches,
                },
            )

        cls = GymClass.objects.create(
            gym=request.gym,
            date=target_date,
            row_order=row_order,
            time_label=result['time_label'],
            duration_minutes=int(raw_dur),
            class_name=class_name,
            template=tpl,
            coach_1=c1,
            coach_2=c2,
            required_coaches=req_coaches,
        )

        created_count = 1
        if scope == 'all_future':
            rolling_starts = {w['week_start'] for w in sync_rolling_window(gym=request.gym)}
            db_starts = set(
                GymClass.objects.filter(gym=request.gym, week_start__gt=cls.week_start)
                .values_list('week_start', flat=True)
                .distinct()
            )
            future_starts = sorted(ws for ws in (rolling_starts | db_starts) if ws > cls.week_start)
            for ws in future_starts:
                f_date = ws + timedelta(days=target_date.weekday())
                f_time_check = evaluate_new_class_proposal(
                    request.gym,
                    f_date,
                    raw_time,
                    raw_dur,
                )
                if not f_time_check['ok_to_save']:
                    continue
                coach_map = {c['id']: c['available'] for c in f_time_check.get('coaches', [])}
                fc1 = c1 if (c1 and coach_map.get(c1.id, True)) else None
                fc2 = c2 if (c2 and coach_map.get(c2.id, True)) else None
                GymClass.objects.create(
                    gym=request.gym,
                    date=f_date,
                    row_order=row_order,
                    time_label=result['time_label'],
                    duration_minutes=int(raw_dur),
                    class_name=class_name,
                    template=tpl,
                    coach_1=fc1,
                    coach_2=fc2,
                    required_coaches=req_coaches,
                )
                created_count += 1

        if scope == 'all_future':
            summary = f'Added recurring class {cls} ({cls.duration_minutes} min) across {created_count} week(s)'
        else:
            summary = f'Added class {cls} ({cls.duration_minutes} min)'
        ScheduleAuditLog.objects.create(
            gym=request.gym,
            actor=request.user,
            action=ScheduleAuditLog.ACTION_OVERRIDE,
            summary=summary,
        )

    return JsonResponse({'ok': True, 'message': summary, 'class_id': cls.id, 'created_count': created_count})


@login_required
@approved_required
@require_POST
def create_next_week_schedule_view(request):
    """Populate a future week's schedule from either the previous week's schedule or standard templates."""
    membership = getattr(request, 'gym_membership', None)
    if membership is None or not membership.is_gym_admin:
        return HttpResponseForbidden('Gym Administrator access required.')

    source = (request.POST.get('source') or 'standard').strip()
    if source not in ('current', 'previous', 'standard'):
        source = 'standard'

    weeks = sync_rolling_window(gym=request.gym)
    target_key = (request.POST.get('target_week') or '').strip()
    target_week = next((w for w in weeks if w['week_key'] == target_key), None)
    if target_week is None:
        target_week = weeks[1] if len(weeks) > 1 else weeks[0]

    next_dates = [d['date'] for d in target_week['days']]
    vac_by_date = get_vacation_user_ids_by_date(request.gym, next_dates)
    prev_week_start = target_week['week_start'] - timedelta(days=7)

    with transaction.atomic():
        GymClass.objects.filter(gym=request.gym, week_start=target_week['week_start']).delete()
        to_create = []

        if source in ('current', 'previous'):
            prev_classes = GymClass.objects.filter(
                gym=request.gym,
                week_start=prev_week_start,
            ).order_by('date', 'row_order', 'time_label')
            for c in prev_classes:
                new_date = c.date + timedelta(days=7)
                on_vac = vac_by_date.get(new_date, set())
                c1 = None if (c.coach_1_id and c.coach_1_id in on_vac) else c.coach_1
                c2 = None if (c.coach_2_id and c.coach_2_id in on_vac) else c.coach_2
                to_create.append(
                    GymClass(
                        gym=request.gym,
                        week_start=target_week['week_start'],
                        date=new_date,
                        day_of_week=c.day_of_week,
                        row_order=c.row_order,
                        time_label=c.time_label,
                        class_name=c.class_name,
                        template=c.template,
                        coach_1=c1,
                        coach_2=c2,
                        required_coaches=c.required_coaches,
                    )
                )
            source_label = "a copy of the previous week's schedule"
        else:
            templates = ClassTemplate.objects.filter(gym=request.gym).select_related('default_coach_1', 'default_coach_2')
            for tpl in templates:
                new_date = target_week['week_start'] + timedelta(days=tpl.day_of_week)
                on_vac = vac_by_date.get(new_date, set())
                c1 = None if (tpl.default_coach_1_id and tpl.default_coach_1_id in on_vac) else tpl.default_coach_1
                c2 = None if (tpl.default_coach_2_id and tpl.default_coach_2_id in on_vac) else tpl.default_coach_2
                to_create.append(
                    GymClass(
                        gym=request.gym,
                        week_start=target_week['week_start'],
                        date=new_date,
                        day_of_week=tpl.day_of_week,
                        row_order=tpl.row_order,
                        time_label=tpl.time_label,
                        class_name=tpl.class_name,
                        template=tpl,
                        coach_1=c1,
                        coach_2=c2,
                        required_coaches=tpl.required_coaches,
                    )
                )
            source_label = 'the standard class schedule'

        if to_create:
            GymClass.objects.bulk_create(to_create)

        ScheduleAuditLog.objects.create(
            gym=request.gym,
            actor=request.user,
            action=ScheduleAuditLog.ACTION_OVERRIDE,
            summary=f"Reset schedule ({target_week['range_label']}) to {source_label}",
        )

    messages.success(request, f"Schedule ({target_week['range_label']}) updated from {source_label}.")
    return redirect(request.POST.get('next') or f"{reverse('schedule:full_schedule')}?week={target_week['week_key']}")


@login_required
@approved_required
def my_classes_view(request):
    ctx = _build_base_context(request)
    return _render_my_classes(request, ctx)


@login_required
@approved_required
def my_schedule_view(request):
    ctx = _build_base_context(request)
    if ctx['is_owner']:
        return _render_owner_home(request, ctx)
    return _render_my_classes(request, ctx)


@login_required
@approved_required
def available_classes_view(request):
    ctx = _build_base_context(request)
    week_scope = request.GET.get('scope', 'all')
    day_filter = request.GET.get('day', 'all')

    open_classes = [c for c in ctx['all_classes'] if c.available_positions_count > 0]
    if week_scope == 'selected':
        open_classes = [c for c in open_classes if c.week_start == ctx['selected_week']['week_start']]
    if day_filter != 'all' and day_filter.isdigit():
        dow = int(day_filter)
        open_classes = [c for c in open_classes if c.day_of_week == dow]

    vac_by_date = get_vacation_user_ids_by_date(request.gym, [c.date for c in open_classes])
    for c in open_classes:
        c.vacation_coach_ids = vac_by_date.get(c.date, set())

    ctx.update(
        {
            'active_view': 'available_classes',
            'week_scope': week_scope,
            'day_filter': day_filter,
            'day_choices': DAY_CHOICES,
            'open_classes': open_classes,
        }
    )
    return render(request, 'schedule/available_classes.html', ctx)


@login_required
@approved_required
def full_schedule_view(request):
    from .services import _parse_start_time

    def _full_sort_key(cls_obj):
        parsed = _parse_start_time(cls_obj.time_label)
        return (cls_obj.date, parsed.hour if parsed else 23, parsed.minute if parsed else 59, cls_obj.row_order, cls_obj.time_label)

    ctx = _build_base_context(request)
    status_filter = request.GET.get('status', 'all')

    week_classes = sorted(
        [c for c in ctx['all_classes'] if c.week_start == ctx['selected_week']['week_start']],
        key=_full_sort_key,
    )
    vac_by_date = get_vacation_user_ids_by_date(request.gym, [c.date for c in week_classes])
    for c in week_classes:
        c.vacation_coach_ids = vac_by_date.get(c.date, set())

    rows = _build_weekly_timetable_rows(week_classes, status_filter=status_filter)

    # Build mobile-friendly 7-day selector + agenda for the selected week
    today_date = timezone.localdate()
    mobile_days = []
    default_mobile_day_index = 0
    for idx, day_obj in enumerate(ctx['selected_week']['days']):
        day_classes = []
        for cls in week_classes:
            if cls.day_of_week != day_obj['day_of_week']:
                continue
            if status_filter == 'needs-coverage' and cls.status == 'green':
                continue
            if status_filter in ('green', 'yellow', 'red') and cls.status != status_filter:
                continue
            day_classes.append(cls)
        if day_obj['date'] == today_date:
            default_mobile_day_index = idx
        mobile_days.append(
            {
                'index': idx,
                'date': day_obj['date'],
                'day_letter': day_obj['date'].strftime('%a')[0],
                'day_num': day_obj['date'].day,
                'label': day_obj['full_label'],
                'classes': day_classes,
                'has_needs_coach': any(c.needs_coach for c in day_classes),
                'is_today': day_obj['date'] == today_date,
            }
        )

    gym_coaches = []
    if ctx['is_owner']:
        memberships = (
            GymMembership.objects.select_related('user', 'user__profile')
            .filter(gym=request.gym, status=GymMembership.STATUS_ACTIVE)
            .order_by('user__first_name', 'user__username')
        )
        for m in memberships:
            u = m.user
            u.gym_color = m.coach_color or (u.profile.color if hasattr(u, 'profile') else '#64748b')
            gym_coaches.append(u)

    ctx.update(
        {
            'active_view': 'full_schedule',
            'status_filter': status_filter,
            'is_future_week': ctx['selected_week']['week_start'] > ctx['weeks'][0]['week_start'],
            'timetable_rows': rows,
            'mobile_days': mobile_days,
            'default_mobile_day_index': default_mobile_day_index,
            'gym_coaches': gym_coaches,
        }
    )
    return render(request, 'schedule/full_schedule.html', ctx)


@login_required
@approved_required
def past_schedules_view(request):
    ctx = _build_base_context(request)
    if not ctx['is_owner']:
        return HttpResponseForbidden('Past schedules are only available to admins.')

    past_weeks = get_past_weeks(4)
    selected_past_key = request.GET.get('past_week') or past_weeks[0]['week_key']
    selected_past_week = next((w for w in past_weeks if w['week_key'] == selected_past_key), past_weeks[0])
    status_filter = request.GET.get('status', 'all')

    week_classes = [
        c for c in ctx['all_classes_with_past'] if c.week_start == selected_past_week['week_start']
    ]

    class_map = {}
    for cls in week_classes:
        if status_filter == 'needs-coverage' and cls.status == 'green':
            continue
        if status_filter in ('green', 'yellow', 'red') and cls.status != status_filter:
            continue
        norm_time = ' '.join((cls.time_label or '').strip().lower().split())
        ro = 1 if (norm_time == '7:30 am' and cls.day_of_week >= 5) else TIME_TO_ROW_ORDER.get(norm_time, cls.row_order)
        class_map.setdefault((ro, cls.day_of_week), []).append(cls)

    rows = []
    for row_def in TIME_ROWS:
        ro = row_def['row_order']
        rows.append(
            {
                'weekday_time': row_def['weekday_time'] or '—',
                'sat_time': row_def['sat_time'] or '—',
                'sun_time': row_def['sun_time'] or '—',
                'mon_fri': [class_map.get((ro, dow), []) for dow in range(5)],
                'saturday': class_map.get((ro, 5), []),
                'weekdays': [class_map.get((ro, dow), []) for dow in range(6)],
                'sunday': class_map.get((ro, 6), []),
            }
        )

    mobile_days = []
    for day_obj in selected_past_week['days']:
        day_classes = [
            c for c in week_classes
            if c.day_of_week == day_obj['day_of_week']
            and not (status_filter == 'needs-coverage' and c.status == 'green')
            and not (status_filter in ('green', 'yellow', 'red') and c.status != status_filter)
        ]
        if day_classes:
            mobile_days.append({'label': day_obj['full_label'], 'classes': day_classes})

    past_week_keys = [w['week_key'] for w in past_weeks]
    past_idx = past_week_keys.index(selected_past_week['week_key']) if selected_past_week['week_key'] in past_week_keys else 0
    prev_past_key = past_week_keys[past_idx + 1] if past_idx + 1 < len(past_week_keys) else None
    next_past_key = past_week_keys[past_idx - 1] if past_idx > 0 else None

    ctx.update(
        {
            'active_view': 'past_schedules',
            'past_weeks': past_weeks,
            'selected_week': selected_past_week,
            'selected_past_key': selected_past_week['week_key'],
            'selected_week_range_with_year': _format_week_range_with_year(selected_past_week['week_start']),
            'prev_past_key': prev_past_key,
            'next_past_key': next_past_key,
            'status_filter': status_filter,
            'timetable_rows': rows,
            'mobile_days': mobile_days,
        }
    )
    return render(request, 'schedule/past_schedules.html', ctx)


@login_required
@approved_required
@require_POST
def release_class_view(request, class_id, slot_index):
    schedule_url = request.build_absolute_uri(reverse('schedule:full_schedule'))
    ok, msg = release_position(request.user, class_id, slot_index, schedule_url=schedule_url, gym=request.gym)
    if ok:
        messages.warning(request, msg)
    else:
        messages.error(request, msg)
    return redirect(request.POST.get('next') or 'schedule:my_schedule')


@login_required
@approved_required
@require_POST
def toggle_open_to_release_view(request, class_id, slot_index):
    ok, msg = toggle_open_to_release(request.user, class_id, slot_index, gym=request.gym)
    if ok:
        messages.info(request, msg)
    else:
        messages.error(request, msg)
    return redirect(request.POST.get('next') or 'schedule:my_schedule')


@login_required
@approved_required
@require_POST
def claim_class_view(request, class_id, slot_index):
    ok, msg = claim_position(request.user, class_id, slot_index, gym=request.gym)
    if ok:
        messages.success(request, msg)
    else:
        messages.error(request, msg)
    return redirect(request.POST.get('next') or 'schedule:available_classes')


@login_required
@approved_required
@require_POST
def admin_assign_coach_view(request, class_id, slot_index):
    """Inline coach assignment from Current Schedule for Gym Admins without leaving the page."""
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    membership = getattr(request, 'gym_membership', None)
    if membership is None or not membership.is_gym_admin:
        if is_ajax:
            return JsonResponse({'ok': False, 'error': 'Gym Administrator access required.'}, status=403)
        return HttpResponseForbidden('Gym Administrator access required.')

    cls = get_object_or_404(GymClass, pk=class_id, gym=request.gym)
    raw_coach_id = (request.POST.get('coach_id') or '').strip()

    field = 'coach_1' if slot_index == 0 else 'coach_2'
    other_field = 'coach_2' if slot_index == 0 else 'coach_1'
    open_field = 'coach_1_open_to_release' if slot_index == 0 else 'coach_2_open_to_release'
    released_field = 'released_by_1' if slot_index == 0 else 'released_by_2'

    new_coach = None
    if raw_coach_id:
        if not raw_coach_id.isdigit():
            if is_ajax:
                return JsonResponse({'ok': False, 'error': 'Invalid coach selection.'}, status=400)
            messages.error(request, 'Invalid coach selection.')
            return redirect(request.POST.get('next') or 'schedule:full_schedule')

        new_coach = (
            User.objects.filter(
                pk=int(raw_coach_id),
                gym_memberships__gym=request.gym,
                gym_memberships__status=GymMembership.STATUS_ACTIVE,
            ).first()
        )
        if new_coach is None:
            if is_ajax:
                return JsonResponse({'ok': False, 'error': 'Selected coach is not an active member of this gym.'}, status=400)
            messages.error(request, 'Selected coach is not an active member of this gym.')
            return redirect(request.POST.get('next') or 'schedule:full_schedule')

        if getattr(cls, other_field) == new_coach:
            err = 'That coach is already assigned to the other position in this class.'
            if is_ajax:
                return JsonResponse({'ok': False, 'error': err}, status=400)
            messages.error(request, err)
            return redirect(request.POST.get('next') or 'schedule:full_schedule')

        vac = get_coach_vacation_on_date(request.gym, new_coach, cls.date)
        if vac is not None:
            coach_name = new_coach.first_name or new_coach.username.capitalize()
            err = f'{coach_name} is on vacation ({vac.start_date:%b %d, %Y} – {vac.end_date:%b %d, %Y}) and cannot be assigned on {cls.date:%b %d, %Y}.'
            if is_ajax:
                return JsonResponse({'ok': False, 'error': err}, status=400)
            messages.error(request, err)
            return redirect(request.POST.get('next') or 'schedule:full_schedule')

    setattr(cls, field, new_coach)
    setattr(cls, open_field, False)
    setattr(cls, released_field, None)
    cls.save(update_fields=[field, open_field, released_field, 'updated_at'])

    coach_label = (new_coach.first_name or new_coach.username) if new_coach else 'Open'
    summary = f'Admin assigned Coach {slot_index + 1} to {coach_label} for {cls}'
    ScheduleAuditLog.objects.create(
        gym=request.gym,
        actor=request.user,
        action=ScheduleAuditLog.ACTION_OVERRIDE,
        summary=summary,
    )

    if is_ajax:
        latest = GymClass.objects.filter(gym=request.gym).aggregate(latest=Max('updated_at'))['latest']
        return JsonResponse(
            {
                'ok': True,
                'message': summary,
                'status': cls.status,
                'version': latest.isoformat() if latest else '0',
            }
        )

    messages.success(request, summary)
    return redirect(request.POST.get('next') or 'schedule:full_schedule')


@login_required
@approved_required
@require_POST
def admin_toggle_required_coaches_view(request, class_id):
    """Mark a class as requiring 1 coach (Done) or restore 2 required coaches."""
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    membership = getattr(request, 'gym_membership', None)
    if membership is None or not membership.is_gym_admin:
        if is_ajax:
            return JsonResponse({'ok': False, 'error': 'Gym Administrator access required.'}, status=403)
        return HttpResponseForbidden('Gym Administrator access required.')

    cls = get_object_or_404(GymClass, pk=class_id, gym=request.gym)
    raw_req = (request.POST.get('required_coaches') or '').strip()
    if raw_req in ('1', '2'):
        new_req = int(raw_req)
    else:
        new_req = 1 if (cls.required_coaches or 2) == 2 else 2

    cls.required_coaches = new_req
    cls.save(update_fields=['required_coaches', 'updated_at'])

    if new_req == 1:
        summary = f'Marked {cls} as 1-coach class (Done)'
    else:
        summary = f'Restored {cls} to 2 required coaches'

    ScheduleAuditLog.objects.create(
        gym=request.gym,
        actor=request.user,
        action=ScheduleAuditLog.ACTION_OVERRIDE,
        summary=summary,
    )

    if is_ajax:
        latest = GymClass.objects.filter(gym=request.gym).aggregate(latest=Max('updated_at'))['latest']
        return JsonResponse(
            {
                'ok': True,
                'message': summary,
                'required_coaches': cls.required_coaches,
                'needs_coach': cls.needs_coach,
                'status': cls.status,
                'version': latest.isoformat() if latest else '0',
            }
        )

    messages.success(request, summary)
    return redirect(request.POST.get('next') or 'schedule:full_schedule')


@login_required
@approved_required
@require_POST
def admin_bulk_assign_view(request, gym_slug=None):
    """Save all coach assignment changes from Current Schedule in one batch."""
    membership = getattr(request, 'gym_membership', None)
    if membership is None or not membership.is_gym_admin:
        return HttpResponseForbidden('Gym Administrator access required.')

    allowed_coaches = {
        u.id: u
        for u in User.objects.filter(
            gym_memberships__gym=request.gym,
            gym_memberships__status=GymMembership.STATUS_ACTIVE,
        )
    }

    # Collect class_ids present in POST keys coach_1_<id> / coach_2_<id>
    class_ids = set()
    for key in request.POST.keys():
        if key.startswith('coach_1_') or key.startswith('coach_2_'):
            raw_id = key.split('_', 2)[2]
            if raw_id.isdigit():
                class_ids.add(int(raw_id))

    classes = list(GymClass.objects.filter(gym=request.gym, pk__in=class_ids))
    vac_by_date = get_vacation_user_ids_by_date(request.gym, [c.date for c in classes])
    updated_count = 0
    errors = []

    for cls in classes:
        raw_c1 = (request.POST.get(f'coach_1_{cls.id}') or '').strip()
        raw_c2 = (request.POST.get(f'coach_2_{cls.id}') or '').strip()

        c1_id = int(raw_c1) if raw_c1.isdigit() and int(raw_c1) in allowed_coaches else None
        c2_id = int(raw_c2) if raw_c2.isdigit() and int(raw_c2) in allowed_coaches else None

        if c1_id and c2_id and c1_id == c2_id:
            errors.append(f'{cls}: cannot assign the same coach to both positions.')
            continue

        on_vac = vac_by_date.get(cls.date, set())
        if c1_id and c1_id != cls.coach_1_id and c1_id in on_vac:
            coach_obj = allowed_coaches[c1_id]
            coach_name = coach_obj.first_name or coach_obj.username.capitalize()
            errors.append(f'{cls}: {coach_name} is on vacation on {cls.date:%b %d, %Y} and cannot be assigned.')
            continue
        if c2_id and c2_id != cls.coach_2_id and c2_id in on_vac:
            coach_obj = allowed_coaches[c2_id]
            coach_name = coach_obj.first_name or coach_obj.username.capitalize()
            errors.append(f'{cls}: {coach_name} is on vacation on {cls.date:%b %d, %Y} and cannot be assigned.')
            continue

        changed_fields = []
        if cls.coach_1_id != c1_id:
            cls.coach_1_id = c1_id
            cls.coach_1_open_to_release = False
            cls.released_by_1 = None
            changed_fields.extend(['coach_1', 'coach_1_open_to_release', 'released_by_1'])
        if cls.coach_2_id != c2_id:
            cls.coach_2_id = c2_id
            cls.coach_2_open_to_release = False
            cls.released_by_2 = None
            changed_fields.extend(['coach_2', 'coach_2_open_to_release', 'released_by_2'])

        if changed_fields:
            changed_fields.append('updated_at')
            cls.save(update_fields=changed_fields)
            updated_count += 1

    if updated_count:
        ScheduleAuditLog.objects.create(
            gym=request.gym,
            actor=request.user,
            action=ScheduleAuditLog.ACTION_OVERRIDE,
            summary=f'Admin saved coach assignments for {updated_count} class(es) on Current Schedule',
        )
        messages.success(request, f'Saved coach assignments for {updated_count} class(es).')
    elif not errors:
        messages.info(request, 'No schedule changes to save.')

    for err in errors:
        messages.error(request, err)

    return redirect(request.POST.get('next') or 'schedule:full_schedule')


@login_required
def api_schedule_version(request, gym_slug=None):
    gym = getattr(request, 'gym', None)
    membership = getattr(request, 'gym_membership', None)
    if gym is None or membership is None or not membership.is_active_member or gym.status != Gym.STATUS_ACTIVE:
        return JsonResponse({'error': 'No active gym workspace'}, status=403)
    reclaim_unclaimed_releases(gym=gym)
    latest = GymClass.objects.filter(gym=gym).aggregate(latest=Max('updated_at'))['latest']
    return JsonResponse({'version': latest.isoformat() if latest else '0'})


@login_required
@approved_required
def time_off_view(request):
    from datetime import date as date_cls
    from django.db.models import Q

    ctx = _build_base_context(request)
    gym = request.gym
    today = timezone.localdate()

    if request.method == 'POST':
        action = request.POST.get('action', 'create')
        if action == 'delete':
            vac_id = request.POST.get('vacation_id')
            vac = get_object_or_404(CoachVacation, pk=vac_id, gym=gym, coach=request.user)
            if vac.start_date < today:
                messages.error(request, 'Past or already-started vacations cannot be deleted.')
            else:
                label = f'{vac.start_date:%b %d, %Y} – {vac.end_date:%b %d, %Y}'
                vac.delete()
                messages.success(request, f'Removed vacation dates ({label}).')
            return redirect('schedule:time_off')

        raw_start = (request.POST.get('start_date') or '').strip()
        raw_end = (request.POST.get('end_date') or '').strip()
        note = (request.POST.get('note') or '').strip()[:255]

        try:
            start_d = date_cls.fromisoformat(raw_start)
            end_d = date_cls.fromisoformat(raw_end)
        except ValueError:
            messages.error(request, 'Please select valid start and end dates.')
            return redirect('schedule:time_off')

        if start_d < today:
            messages.error(request, 'Vacation start date must be today or in the future.')
            return redirect('schedule:time_off')
        if end_d < start_d:
            messages.error(request, 'End date must be on or after the start date.')
            return redirect('schedule:time_off')

        if action == 'edit':
            vac_id = request.POST.get('vacation_id')
            vac = get_object_or_404(CoachVacation, pk=vac_id, gym=gym, coach=request.user)
            if vac.start_date < today:
                messages.error(request, 'Past or already-started vacations cannot be edited.')
                return redirect('schedule:time_off')
            vac.start_date = start_d
            vac.end_date = end_d
            vac.note = note
            vac.save(update_fields=['start_date', 'end_date', 'note', 'updated_at'])
            messages.success(request, f'Updated vacation dates to {start_d:%b %d, %Y} – {end_d:%b %d, %Y}.')
        else:
            CoachVacation.objects.create(
                gym=gym,
                coach=request.user,
                start_date=start_d,
                end_date=end_d,
                note=note,
            )
            messages.success(
                request,
                f'Vacation saved for {start_d:%b %d, %Y} – {end_d:%b %d, %Y}. You will be marked unavailable for classes during these dates.',
            )

        overlapping_count = GymClass.objects.filter(
            gym=gym,
            date__gte=start_d,
            date__lte=end_d,
        ).filter(Q(coach_1=request.user) | Q(coach_2=request.user)).count()
        if overlapping_count:
            messages.info(
                request,
                f'Heads up: you are currently assigned to {overlapping_count} class(es) during those dates. Please release them on My Classes.',
            )
        return redirect('schedule:time_off')

    all_vacations = list(CoachVacation.objects.filter(gym=gym, coach=request.user))
    upcoming_vacations = [v for v in all_vacations if v.end_date >= today]
    past_vacations = [v for v in reversed(all_vacations) if v.end_date < today]

    ctx.update(
        {
            'active_view': 'time_off',
            'today': today,
            'today_iso': today.isoformat(),
            'upcoming_vacations': upcoming_vacations,
            'past_vacations': past_vacations,
        }
    )
    return render(request, 'schedule/time_off.html', ctx)


@login_required
@approved_required
def ai_assistant_view(request, gym_slug=None):
    ctx = _build_base_context(request)
    if not ctx['is_owner']:
        return HttpResponseForbidden('Spotter AI Assistant is only available to gym owners/admins.')

    ctx.update(
        {
            'active_view': 'ai_assistant',
        }
    )
    return render(request, 'schedule/ai_assistant.html', ctx)


@login_required
@approved_required
def ai_analyze_view(request, gym_slug=None):
    from .ai_assistant import analyze_week_schedule, enrich_with_llm

    ctx = _build_base_context(request)
    if not ctx['is_owner']:
        return JsonResponse({'ok': False, 'error': 'Gym Administrator access required.'}, status=403)

    try:
        analysis = analyze_week_schedule(request.gym, ctx['selected_week'])
        analysis = enrich_with_llm(analysis, request.gym.name)
    except Exception:
        return JsonResponse(
            {'ok': False, 'error': 'Could not retrieve or analyze schedule data. Please try again.'},
            status=500,
        )

    return JsonResponse({'ok': True, 'analysis': analysis})


@login_required
@approved_required
@require_POST
def ai_dismiss_recommendation_view(request, gym_slug=None):
    ctx = _build_base_context(request)
    if not ctx['is_owner']:
        return JsonResponse({'ok': False, 'error': 'Gym Administrator access required.'}, status=403)

    analysis_id = (request.POST.get('analysis_id') or '').strip()
    issue_id = (request.POST.get('issue_id') or '').strip()
    if not analysis_id or not issue_id:
        return JsonResponse({'ok': False, 'error': 'Missing analysis or issue identifier.'}, status=400)

    dismissed = request.session.get('ai_dismissed', {})
    bucket_key = f'{request.gym.id}:{analysis_id}'
    bucket = set(dismissed.get(bucket_key, []))
    bucket.add(issue_id)
    dismissed[bucket_key] = list(bucket)
    request.session['ai_dismissed'] = dismissed
    request.session.modified = True
    return JsonResponse({'ok': True, 'issue_id': issue_id})


@login_required
@approved_required
@require_POST
def ai_apply_recommendation_view(request, gym_slug=None):
    from .ai_assistant import revalidate_and_assign_coach

    ctx = _build_base_context(request)
    if not ctx['is_owner']:
        return JsonResponse({'ok': False, 'error': 'Gym Administrator access required.'}, status=403)

    raw_class_id = (request.POST.get('class_id') or '').strip()
    raw_slot = (request.POST.get('slot_index') or '').strip()
    raw_coach_id = (request.POST.get('coach_id') or '').strip()
    if not (raw_class_id.isdigit() and raw_slot.isdigit() and raw_coach_id.isdigit()):
        return JsonResponse({'ok': False, 'error': 'Invalid assignment parameters.'}, status=400)

    ok, msg = revalidate_and_assign_coach(
        request.gym,
        request.user,
        int(raw_class_id),
        int(raw_slot),
        int(raw_coach_id),
    )
    if not ok:
        return JsonResponse({'ok': False, 'error': msg}, status=400)
    return JsonResponse({'ok': True, 'message': msg})


@login_required
@approved_required
@require_POST
def ai_ask_view(request, gym_slug=None):
    from .ai_assistant import analyze_week_schedule, ask_ai_about_schedule

    ctx = _build_base_context(request)
    if not ctx['is_owner']:
        return JsonResponse({'ok': False, 'error': 'Gym Administrator access required.'}, status=403)

    question = (request.POST.get('question') or '').strip()
    if not question:
        return JsonResponse({'ok': False, 'error': 'Please enter a question.'}, status=400)

    analysis = analyze_week_schedule(request.gym, ctx['selected_week'])
    ok, answer_or_err = ask_ai_about_schedule(analysis, question, request.gym.name)
    if not ok:
        return JsonResponse({'ok': False, 'error': answer_or_err}, status=503)
    return JsonResponse({'ok': True, 'answer': answer_or_err})
