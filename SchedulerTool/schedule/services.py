from datetime import datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from gyms.models import CoachVacation, Gym, GymMembership
from gyms.tenancy import PILOT_GYM_SLUG
from .models import ClassTemplate, GymClass, ScheduleAuditLog
from .notifications import notify_coverage_event

TIME_ROWS = [
    {'row_order': 1, 'weekday_time': '5:30 AM', 'sat_time': '7:30 AM', 'sun_time': '7:30 AM'},
    {'row_order': 2, 'weekday_time': '6:30 AM', 'sat_time': '8:45 AM', 'sun_time': '8:30 AM'},
    {'row_order': 3, 'weekday_time': '7:30 AM', 'sat_time': '10:00 AM', 'sun_time': '9:30 AM'},
    {'row_order': 4, 'weekday_time': None, 'sat_time': None, 'sun_time': '10:30 AM'},
    {'row_order': 5, 'weekday_time': '9:15 AM', 'sat_time': None, 'sun_time': None},
    {'row_order': 6, 'weekday_time': '12:15 PM', 'sat_time': None, 'sun_time': None},
    {'row_order': 7, 'weekday_time': '4:30 PM', 'sat_time': None, 'sun_time': None},
    {'row_order': 8, 'weekday_time': '5:30 PM', 'sat_time': None, 'sun_time': None},
    {'row_order': 9, 'weekday_time': '6:30 PM', 'sat_time': None, 'sun_time': None},
]


def get_monday_of_current_week(ref_date=None):
    today = ref_date or timezone.localdate()
    return today - timedelta(days=today.weekday())


def get_rolling_weeks(count=4):
    base_monday = get_monday_of_current_week()
    weeks = []
    for idx in range(count):
        monday = base_monday + timedelta(days=idx * 7)
        sunday = monday + timedelta(days=6)
        days = []
        for offset in range(7):
            dt = monday + timedelta(days=offset)
            days.append(
                {
                    'day_of_week': offset,
                    'date': dt,
                    'short_label': dt.strftime('%a %#d') if hasattr(dt, 'strftime') else str(dt),
                    'header_label': f"{['Mon', 'Tues', 'Weds', 'Thurs', 'Fri', 'Sat', 'Sun'][offset]} {dt.day}",
                    'full_label': dt.strftime('%a, %b ') + str(dt.day),
                }
            )
        weeks.append(
            {
                'week_key': monday.isoformat(),
                'week_start': monday,
                'week_number': idx + 1,
                'title': 'Week 1 (This Week)' if idx == 0 else f'Week {idx + 1}',
                'range_label': f'{monday.strftime("%b")} {monday.day} – {sunday.strftime("%b")} {sunday.day}',
                'days': days,
            }
        )
    return weeks


def get_past_weeks(count=4):
    """Return the previous `count` completed weeks (most recent first)."""
    base_monday = get_monday_of_current_week()
    weeks = []
    for idx in range(1, count + 1):
        monday = base_monday - timedelta(days=idx * 7)
        sunday = monday + timedelta(days=6)
        days = []
        for offset in range(7):
            dt = monday + timedelta(days=offset)
            days.append(
                {
                    'day_of_week': offset,
                    'date': dt,
                    'short_label': dt.strftime('%a %#d') if hasattr(dt, 'strftime') else str(dt),
                    'header_label': f"{['Mon', 'Tues', 'Weds', 'Thurs', 'Fri', 'Sat', 'Sun'][offset]} {dt.day}",
                    'full_label': dt.strftime('%a, %b ') + str(dt.day),
                }
            )
        weeks.append(
            {
                'week_key': monday.isoformat(),
                'week_start': monday,
                'week_number': idx,
                'title': 'Last Week' if idx == 1 else f'{idx} Weeks Ago',
                'range_label': f'{monday.strftime("%b")} {monday.day} – {sunday.strftime("%b")} {sunday.day}',
                'days': days,
            }
        )
    return weeks


def _resolve_default_gym(gym=None):
    if gym is not None:
        return gym
    return Gym.objects.filter(slug=PILOT_GYM_SLUG).first() or Gym.objects.first()


@transaction.atomic
def sync_rolling_window(gym=None):
    """Keep a single gym's schedule synchronized with its past & upcoming rolling windows."""
    gym = _resolve_default_gym(gym)
    if gym is None:
        return get_rolling_weeks(4)

    config = getattr(gym, 'configuration', None)
    past_count = config.past_weeks_retention if config else 4
    upcoming_count = config.upcoming_weeks_horizon if config else 4

    weeks = get_rolling_weeks(upcoming_count)
    past_weeks = get_past_weeks(past_count)
    retained_mondays = {w['week_start'] for w in weeks} | {w['week_start'] for w in past_weeks}

    # Only prune weeks older than retention window for THIS gym
    GymClass.objects.filter(gym=gym).exclude(week_start__in=retained_mondays).delete()

    templates = list(
        ClassTemplate.objects.filter(gym=gym).select_related('default_coach_1', 'default_coach_2')
    )
    if not templates:
        return weeks

    existing_weeks = set(GymClass.objects.filter(gym=gym).values_list('week_start', flat=True).distinct())
    missing_dates = [
        w['week_start'] + timedelta(days=tpl.day_of_week)
        for w in weeks
        if w['week_start'] not in existing_weeks
        for tpl in templates
    ]
    vac_by_date = get_vacation_user_ids_by_date(gym, missing_dates)

    to_create = []
    for w in weeks:
        if w['week_start'] not in existing_weeks:
            for tpl in templates:
                class_date = w['week_start'] + timedelta(days=tpl.day_of_week)
                on_vac = vac_by_date.get(class_date, set())
                c1 = None if (tpl.default_coach_1_id and tpl.default_coach_1_id in on_vac) else tpl.default_coach_1
                c2 = None if (tpl.default_coach_2_id and tpl.default_coach_2_id in on_vac) else tpl.default_coach_2
                to_create.append(
                    GymClass(
                        gym=gym,
                        week_start=w['week_start'],
                        date=class_date,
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

    if to_create:
        GymClass.objects.bulk_create(to_create)

    reclaim_unclaimed_releases(gym=gym)
    return weeks


AUTO_REASSIGN_CUTOFF_HOURS = 6


def get_class_start_datetime(cls):
    """Return timezone-aware start datetime of a GymClass in its gym's configured timezone."""
    if not cls.date or not cls.time_label:
        return None
    norm = ' '.join(cls.time_label.strip().upper().split())
    parsed_time = None
    for fmt in ('%I:%M %p', '%I:%M%p', '%H:%M'):
        try:
            parsed_time = datetime.strptime(norm, fmt).time()
            break
        except ValueError:
            continue
    if parsed_time is None:
        return None

    config = getattr(cls.gym, 'configuration', None)
    tz_name = config.timezone if config and config.timezone else 'America/Los_Angeles'
    try:
        tz = ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        tz = timezone.get_current_timezone()
    return datetime.combine(cls.date, parsed_time, tzinfo=tz)


@transaction.atomic
def reclaim_unclaimed_releases(gym=None, now=None):
    """
    Reassign any unclaimed released positions back to the original releasing coach
    once the current time is within 6 hours of the class start time.
    """
    current_time = now or timezone.now()
    cutoff_date_limit = (current_time + timedelta(days=2)).date()

    candidate_qs = GymClass.objects.filter(date__lte=cutoff_date_limit).filter(
        Q(coach_1__isnull=True, released_by_1__isnull=False)
        | Q(coach_2__isnull=True, released_by_2__isnull=False)
    )
    if gym is not None:
        candidate_qs = candidate_qs.filter(gym=gym)

    candidate_ids = list(candidate_qs.values_list('id', flat=True))
    if not candidate_ids:
        return 0

    # Lock only GymClass rows (avoid select_for_update with nullable outer joins on PostgreSQL)
    locked_classes = list(GymClass.objects.select_for_update().filter(pk__in=candidate_ids))

    reassigned_count = 0
    for cls in locked_classes:
        class_start = get_class_start_datetime(cls)
        if class_start is None:
            continue
        if current_time < class_start - timedelta(hours=AUTO_REASSIGN_CUTOFF_HOURS):
            continue

        updated_fields = []
        for slot_index, (coach_field, rel_field, open_field) in enumerate(
            [
                ('coach_1', 'released_by_1', 'coach_1_open_to_release'),
                ('coach_2', 'released_by_2', 'coach_2_open_to_release'),
            ]
        ):
            original_coach = getattr(cls, rel_field)
            if getattr(cls, coach_field) is None and original_coach is not None:
                other_field = 'coach_2' if slot_index == 0 else 'coach_1'
                on_vacation = get_coach_vacation_on_date(cls.gym, original_coach, cls.date) is not None
                if getattr(cls, other_field) != original_coach and not on_vacation:
                    setattr(cls, coach_field, original_coach)
                    setattr(cls, open_field, False)
                    updated_fields.extend([coach_field, open_field])
                    reassigned_count += 1
                    coach_name = original_coach.first_name or original_coach.username.capitalize()
                    ScheduleAuditLog.objects.create(
                        gym=cls.gym,
                        actor=original_coach,
                        action=ScheduleAuditLog.ACTION_AUTO_REASSIGN,
                        summary=f'Auto-reassigned Coach {slot_index + 1} back to {coach_name} for {cls} (6-hour cutoff)',
                    )
                setattr(cls, rel_field, None)
                updated_fields.append(rel_field)

        if updated_fields:
            updated_fields.append('updated_at')
            cls.save(update_fields=list(dict.fromkeys(updated_fields)))

    return reassigned_count


def get_coach_vacation_on_date(gym, user, target_date):
    """Return the CoachVacation covering `target_date` (inclusive) for `user` in `gym`, or None."""
    if not gym or not user or not getattr(user, 'is_authenticated', False) or not target_date:
        return None
    return (
        CoachVacation.objects.filter(
            gym=gym,
            coach=user,
            start_date__lte=target_date,
            end_date__gte=target_date,
        )
        .order_by('start_date')
        .first()
    )


def get_vacation_user_ids_by_date(gym, dates):
    """Return a dict mapping each date in `dates` to the set of coach user IDs on vacation."""
    dates_list = sorted({d for d in dates if d is not None})
    result = {d: set() for d in dates_list}
    if not gym or not dates_list:
        return result
    min_date, max_date = dates_list[0], dates_list[-1]
    vacations = CoachVacation.objects.filter(
        gym=gym,
        start_date__lte=max_date,
        end_date__gte=min_date,
    ).values_list('coach_id', 'start_date', 'end_date')
    for coach_id, start_d, end_d in vacations:
        for d in dates_list:
            if start_d <= d <= end_d:
                result[d].add(coach_id)
    return result


def is_coach_user(user, gym=None):
    if not user or not user.is_authenticated:
        return False
    if gym is not None:
        return GymMembership.objects.filter(
            gym=gym,
            user=user,
            status=GymMembership.STATUS_ACTIVE,
        ).exists()
    if user.is_superuser:
        return True
    profile = getattr(user, 'profile', None)
    return profile is not None and profile.is_account_approved


@transaction.atomic
def release_position(user, class_id, slot_index, schedule_url=None, gym=None):
    qs = GymClass.objects.select_for_update().select_related('gym')
    if gym is not None:
        qs = qs.filter(gym=gym)
    cls = qs.filter(pk=class_id).first()
    if cls is None:
        return False, 'Class not found.'

    if cls.gym.status != Gym.STATUS_ACTIVE:
        return False, 'This gym workspace is currently inactive.'

    config = getattr(cls.gym, 'configuration', None)
    if config is not None and not config.enable_shift_releases:
        return False, 'Shift releases are disabled for this gym.'

    if not is_coach_user(user, gym=cls.gym):
        return False, 'Only active members of this gym can release their assigned classes.'

    field = 'coach_1' if slot_index == 0 else 'coach_2'
    open_field = 'coach_1_open_to_release' if slot_index == 0 else 'coach_2_open_to_release'
    released_field = 'released_by_1' if slot_index == 0 else 'released_by_2'
    if getattr(cls, field) != user:
        return False, 'You can only release a coaching position assigned to you.'

    class_start = get_class_start_datetime(cls)
    should_auto_reclaim = (
        class_start is not None and timezone.now() < class_start - timedelta(hours=AUTO_REASSIGN_CUTOFF_HOURS)
    )

    setattr(cls, field, None)
    setattr(cls, open_field, False)
    setattr(cls, released_field, user if should_auto_reclaim else None)
    cls.save(update_fields=[field, open_field, released_field, 'updated_at'])

    actor_name = user.first_name or user.username.capitalize()
    summary = f'{actor_name} released Coach {slot_index + 1} for {cls}'
    ScheduleAuditLog.objects.create(
        gym=cls.gym,
        actor=user,
        action=ScheduleAuditLog.ACTION_RELEASE,
        summary=summary,
    )
    transaction.on_commit(lambda: notify_coverage_event('release', cls, user, slot_index, summary, schedule_url=schedule_url))
    return True, summary


@transaction.atomic
def toggle_open_to_release(user, class_id, slot_index, gym=None):
    """Mark or unmark an assigned position as 'Open to release' without removing the coach."""
    qs = GymClass.objects.select_for_update().select_related('gym')
    if gym is not None:
        qs = qs.filter(gym=gym)
    cls = qs.filter(pk=class_id).first()
    if cls is None:
        return False, 'Class not found.'

    if cls.gym.status != Gym.STATUS_ACTIVE:
        return False, 'This gym workspace is currently inactive.'

    config = getattr(cls.gym, 'configuration', None)
    if config is not None and not config.enable_shift_releases:
        return False, 'Shift releases are disabled for this gym.'

    if not is_coach_user(user, gym=cls.gym):
        return False, 'Only active members of this gym can update their assigned classes.'

    field = 'coach_1' if slot_index == 0 else 'coach_2'
    open_field = 'coach_1_open_to_release' if slot_index == 0 else 'coach_2_open_to_release'
    if getattr(cls, field) != user:
        return False, 'You can only mark a coaching position assigned to you.'

    new_state = not getattr(cls, open_field)
    setattr(cls, open_field, new_state)
    cls.save(update_fields=[open_field, 'updated_at'])

    actor_name = user.first_name or user.username.capitalize()
    state_label = 'marked Open to Release' if new_state else 'cancelled Open to Release for'
    summary = f'{actor_name} {state_label} Coach {slot_index + 1} for {cls}'
    ScheduleAuditLog.objects.create(
        gym=cls.gym,
        actor=user,
        action=ScheduleAuditLog.ACTION_OPEN_TO_RELEASE,
        summary=summary,
    )
    return True, summary


@transaction.atomic
def claim_position(user, class_id, slot_index, gym=None):
    qs = GymClass.objects.select_for_update().select_related('gym')
    if gym is not None:
        qs = qs.filter(gym=gym)
    cls = qs.filter(pk=class_id).first()
    if cls is None:
        return False, 'Class not found.'

    if cls.gym.status != Gym.STATUS_ACTIVE:
        return False, 'This gym workspace is currently inactive.'

    config = getattr(cls.gym, 'configuration', None)
    if config is not None and not config.enable_shift_claims:
        return False, 'Shift claims are disabled for this gym.'

    if not is_coach_user(user, gym=cls.gym):
        return False, 'Only active members of this gym can claim available classes.'

    vacation = get_coach_vacation_on_date(cls.gym, user, cls.date)
    if vacation is not None:
        return (
            False,
            f'You cannot claim this shift because you have scheduled vacation from '
            f'{vacation.start_date:%b %d, %Y} to {vacation.end_date:%b %d, %Y}.',
        )

    field = 'coach_1' if slot_index == 0 else 'coach_2'
    other_field = 'coach_2' if slot_index == 0 else 'coach_1'
    open_field = 'coach_1_open_to_release' if slot_index == 0 else 'coach_2_open_to_release'
    released_field = 'released_by_1' if slot_index == 0 else 'released_by_2'

    # Enforce 6-hour auto-reassignment cutoff before allowing a claim
    if getattr(cls, field) is None and getattr(cls, released_field) is not None:
        class_start = get_class_start_datetime(cls)
        if class_start is not None and timezone.now() >= class_start - timedelta(hours=AUTO_REASSIGN_CUTOFF_HOURS):
            reclaim_unclaimed_releases(gym=cls.gym)
            cls.refresh_from_db()

    current_coach = getattr(cls, field)
    is_open_to_release = bool(getattr(cls, open_field))

    if current_coach == user:
        return False, 'You are already assigned to this position.'
    if current_coach is not None and not is_open_to_release:
        return False, 'This position has already been claimed by another coach.'
    if (cls.required_coaches or 2) == 1 and current_coach is None and getattr(cls, other_field) is not None:
        return False, 'This class only requires 1 coach and is already covered.'
    if getattr(cls, other_field) == user:
        return False, 'You are already assigned to the other position in this class.'

    setattr(cls, field, user)
    setattr(cls, open_field, False)
    setattr(cls, released_field, None)
    cls.save(update_fields=[field, open_field, released_field, 'updated_at'])

    actor_name = user.first_name or user.username.capitalize()
    summary = f'{actor_name} claimed Coach {slot_index + 1} for {cls}'
    ScheduleAuditLog.objects.create(
        gym=cls.gym,
        actor=user,
        action=ScheduleAuditLog.ACTION_CLAIM,
        summary=summary,
    )
    transaction.on_commit(lambda: notify_coverage_event('claim', cls, user, slot_index, summary))
    return True, summary


def _parse_start_time(raw_time):
    norm = ' '.join((raw_time or '').strip().upper().split())
    for fmt in ('%H:%M', '%I:%M %p', '%I:%M%p'):
        try:
            return datetime.strptime(norm, fmt).time()
        except ValueError:
            continue
    return None


def evaluate_new_class_proposal(gym, target_date, raw_start_time, duration_minutes, coach_1_id=None, coach_2_id=None):
    """Validate proposed class time, duration, overlaps, and coach availability for `gym`."""
    parsed_time = _parse_start_time(raw_start_time)
    if parsed_time is None:
        return {
            'ok_to_save': False,
            'time_label': '',
            'class_conflicts': [],
            'coaches': [],
            'errors': ['Please enter a valid start time.'],
        }

    try:
        dur = int(duration_minutes)
    except (TypeError, ValueError):
        dur = 0
    if dur < 15 or dur > 240:
        return {
            'ok_to_save': False,
            'time_label': '',
            'class_conflicts': [],
            'coaches': [],
            'errors': ['Duration must be between 15 and 240 minutes.'],
        }

    config = getattr(gym, 'configuration', None)
    tz_name = config.timezone if config and config.timezone else 'America/Los_Angeles'
    try:
        tz = ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        tz = timezone.get_current_timezone()

    proposed_start = datetime.combine(target_date, parsed_time, tzinfo=tz)
    proposed_end = proposed_start + timedelta(minutes=dur)
    time_label = parsed_time.strftime('%I:%M %p').lstrip('0')

    existing_classes = list(
        GymClass.objects.filter(gym=gym, date=target_date)
        .select_related('coach_1', 'coach_2')
        .order_by('row_order', 'time_label')
    )

    class_conflicts = []
    overlapping_classes = []
    for ex in existing_classes:
        ex_start = get_class_start_datetime(ex)
        if ex_start is None:
            continue
        ex_end = ex_start + timedelta(minutes=(ex.duration_minutes or 45))
        if proposed_start < ex_end and ex_start < proposed_end:
            overlapping_classes.append(ex)
            class_conflicts.append(
                {
                    'id': ex.id,
                    'time_label': ex.time_label,
                    'class_name': ex.class_name,
                    'duration_minutes': ex.duration_minutes or 45,
                }
            )

    vac_ids = get_vacation_user_ids_by_date(gym, [target_date]).get(target_date, set())
    memberships = list(
        GymMembership.objects.filter(gym=gym, status=GymMembership.STATUS_ACTIVE)
        .select_related('user')
        .order_by('user__first_name', 'user__username')
    )

    coaches = []
    coach_map = {}
    for m in memberships:
        uid = m.user_id
        if uid in vac_ids:
            vac = get_coach_vacation_on_date(gym, m.user, target_date)
            reason = f'On vacation ({vac.start_date:%b %d} – {vac.end_date:%b %d})' if vac else 'On vacation'
            available = False
        else:
            busy_cls = next((ex for ex in overlapping_classes if ex.coach_1_id == uid or ex.coach_2_id == uid), None)
            if busy_cls is not None:
                reason = f'Already coaching {busy_cls.time_label}'
                available = False
            else:
                reason = 'Free'
                available = True

        entry = {
            'id': uid,
            'name': m.display_name,
            'available': available,
            'status_label': reason,
        }
        coaches.append(entry)
        coach_map[uid] = entry

    errors = []
    if class_conflicts:
        conflict_labels = ', '.join(
            f'{c["time_label"]}{" (" + c["class_name"] + ")" if c["class_name"] else ""}'
            for c in class_conflicts
        )
        errors.append(
            f'Overlaps with existing class on {target_date:%b %d, %Y}: {conflict_labels}. '
            f'Adjust the date, start time, or duration.'
        )

    c1_id = int(coach_1_id) if str(coach_1_id or '').isdigit() else None
    c2_id = int(coach_2_id) if str(coach_2_id or '').isdigit() else None

    if c1_id and c2_id and c1_id == c2_id:
        errors.append('Coach 1 and Coach 2 must be different coaches.')

    for slot_label, cid in (('Coach 1', c1_id), ('Coach 2', c2_id)):
        if cid is not None:
            c_info = coach_map.get(cid)
            if c_info is None:
                errors.append(f'{slot_label} is not an active member of this gym.')
            elif not c_info['available']:
                errors.append(f'{slot_label} ({c_info["name"]}) is unavailable: {c_info["status_label"]}.')

    return {
        'ok_to_save': len(errors) == 0,
        'time_label': time_label,
        'class_conflicts': class_conflicts,
        'coaches': coaches,
        'errors': errors,
    }
