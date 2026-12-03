from datetime import datetime
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from platform_dashboard.services import send_invitation_email
from schedule.models import ClassTemplate, DAY_CHOICES, GymClass, ScheduleAuditLog, TIME_TO_ROW_ORDER
from schedule.services import get_rolling_weeks, sync_rolling_window

from .forms import ClassTemplateForm, GymBrandingForm, GymConfigurationForm, InviteMemberForm
from .models import Gym, GymBranding, GymConfiguration, GymInvitation, GymMembership
from .tenancy import SESSION_ACTIVE_GYM_KEY, get_default_gym_for_user, get_gym_and_membership


def gym_admin_required(view_func):
    """Strict guard: only active Gym Administrators of the current gym may access."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        gym = getattr(request, 'gym', None)
        membership = getattr(request, 'gym_membership', None)
        is_explicit_workspace = request.path.startswith('/g/')
        if not is_explicit_workspace and (gym is None or membership is None):
            gym, membership = get_default_gym_for_user(request.user)
            request.gym = gym
            request.gym_membership = membership

        if gym is None or gym.status != Gym.STATUS_ACTIVE:
            return HttpResponseForbidden('Gym workspace is unavailable.')
        if membership is None or not membership.is_gym_admin:
            return HttpResponseForbidden('Gym Administrator access required.')
        return view_func(request, *args, **kwargs)

    return _wrapped


@login_required
def switch_gym_view(request, gym_slug):
    """Securely switch active gym workspace only if user holds an active membership."""
    gym, membership = get_gym_and_membership(request.user, gym_slug)
    if gym is None or gym.status != Gym.STATUS_ACTIVE or membership is None or not membership.is_active_member:
        return HttpResponseForbidden('You do not have access to switch to that gym.')
    request.session[SESSION_ACTIVE_GYM_KEY] = gym.slug
    messages.success(request, f'Switched workspace to {gym.name}.')
    return redirect('gym_workspace:my_schedule', gym_slug=gym.slug)


@login_required
@gym_admin_required
def gym_admin_dashboard_view(request, gym_slug=None):
    gym = request.gym
    members_count = GymMembership.objects.filter(gym=gym, status=GymMembership.STATUS_ACTIVE).count()
    templates_count = ClassTemplate.objects.filter(gym=gym).count()
    weeks = sync_rolling_window(gym=gym)
    active_mondays = {w['week_start'] for w in weeks}
    upcoming_classes = GymClass.objects.filter(gym=gym, week_start__in=active_mondays)
    open_slots = sum(c.open_positions_count for c in upcoming_classes)
    pending_approvals = GymMembership.objects.filter(gym=gym, status=GymMembership.STATUS_INVITED).count()
    recent_logs = ScheduleAuditLog.objects.filter(gym=gym).select_related('actor')[:10]

    return render(
        request,
        'gyms/admin_dashboard.html',
        {
            'active_view': 'gym_admin',
            'is_owner': True,
            'gym': gym,
            'members_count': members_count,
            'templates_count': templates_count,
            'open_slots': open_slots,
            'pending_approvals': pending_approvals,
            'recent_logs': recent_logs,
        },
    )


@login_required
@gym_admin_required
def gym_admin_coaches_view(request, gym_slug=None):
    gym = request.gym
    memberships = (
        GymMembership.objects.filter(gym=gym)
        .select_related('user')
        .order_by('-status', 'role', 'user__first_name', 'user__username')
    )

    return render(
        request,
        'gyms/admin_coaches.html',
        {
            'active_view': 'gym_admin',
            'is_owner': True,
            'gym': gym,
            'memberships': memberships,
        },
    )


@login_required
@gym_admin_required
@require_POST
def gym_admin_member_update_view(request, membership_id, gym_slug=None):
    gym = request.gym
    member = get_object_or_404(GymMembership, pk=membership_id, gym=gym)
    action = request.POST.get('action')
    if action == 'toggle_status':
        member.status = (
            GymMembership.STATUS_SUSPENDED
            if member.status == GymMembership.STATUS_ACTIVE
            else GymMembership.STATUS_ACTIVE
        )
        member.save(update_fields=['status', 'updated_at'])
        profile = getattr(member.user, 'profile', None)
        if profile is not None:
            profile.is_approved = (member.status == GymMembership.STATUS_ACTIVE)
            profile.save(update_fields=['is_approved'])
        messages.success(request, f'Updated {member.display_name} status to {member.get_status_display()}.')
    elif action == 'update_color':
        color = request.POST.get('coach_color', '').strip()
        if color:
            member.coach_color = color[:16]
            member.save(update_fields=['coach_color', 'updated_at'])
            profile = getattr(member.user, 'profile', None)
            if profile is not None:
                profile.color = member.coach_color
                profile.save(update_fields=['color'])
            messages.success(request, f'Updated color for {member.display_name}.')
    elif action == 'toggle_role':
        if member.user_id == request.user.id:
            messages.error(request, 'You cannot demote your own administrator role.')
        else:
            member.role = (
                GymMembership.ROLE_COACH
                if member.role == GymMembership.ROLE_ADMIN
                else GymMembership.ROLE_ADMIN
            )
            member.save(update_fields=['role', 'updated_at'])
            messages.success(request, f'Updated {member.display_name} role to {member.get_role_display()}.')

    return redirect(request.POST.get('next') or request.META.get('HTTP_REFERER') or reverse('gyms:admin_coaches'))


def _compute_row_order_and_slug(gym, day_of_week, time_label):
    norm_time = ' '.join((time_label or '').strip().lower().split())
    if norm_time == '7:30 am' and day_of_week >= 5:
        row_order = 1
    elif norm_time in TIME_TO_ROW_ORDER:
        row_order = TIME_TO_ROW_ORDER[norm_time]
    else:
        row_order = 99
        for fmt in ('%I:%M %p', '%I:%M%p', '%H:%M'):
            try:
                parsed = datetime.strptime(norm_time, fmt)
                row_order = max(1, (parsed.hour * 60 + parsed.minute) // 15)
                break
            except ValueError:
                continue

    day_slug = dict(DAY_CHOICES).get(day_of_week, str(day_of_week)).lower()[:3]
    base_slug = slugify(f'{day_slug}-{norm_time}')[:34] or f'{day_slug}-class'
    candidate = base_slug
    counter = 2
    while ClassTemplate.objects.filter(gym=gym, slug=candidate).exists():
        candidate = f'{base_slug}-{counter}'
        counter += 1
    return row_order, candidate


@login_required
@gym_admin_required
def gym_admin_templates_view(request, gym_slug=None):
    gym = request.gym
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'sync_weeks':
            weeks = sync_rolling_window(gym=gym)
            messages.success(request, f'Synchronized {len(weeks)} rolling weeks from templates.')
            return redirect(request.path)

        form = ClassTemplateForm(request.POST, gym=gym)
        if form.is_valid():
            tpl = form.save(commit=False)
            tpl.gym = gym
            row_order, auto_slug = _compute_row_order_and_slug(gym, tpl.day_of_week, tpl.time_label)
            tpl.row_order = row_order
            tpl.slug = auto_slug
            tpl.save()
            messages.success(request, f'Created class template "{tpl}".')
            return redirect(request.path)
    else:
        form = ClassTemplateForm(gym=gym)

    templates = ClassTemplate.objects.filter(gym=gym).select_related('default_coach_1', 'default_coach_2').order_by('day_of_week', 'row_order', 'time_label')
    return render(
        request,
        'gyms/admin_templates.html',
        {
            'active_view': 'gym_admin',
            'is_owner': True,
            'gym': gym,
            'form': form,
            'templates': templates,
        },
    )


@login_required
@gym_admin_required
@require_POST
def gym_admin_template_delete_view(request, template_id, gym_slug=None):
    gym = request.gym
    tpl = get_object_or_404(ClassTemplate, pk=template_id, gym=gym)
    tpl.delete()
    messages.success(request, 'Class template deleted.')
    return redirect(request.POST.get('next') or request.META.get('HTTP_REFERER') or reverse('gyms:admin_templates'))


@login_required
@gym_admin_required
def gym_admin_classes_view(request, gym_slug=None):
    gym = request.gym
    weeks = get_rolling_weeks(4)
    selected_week_key = request.GET.get('week') or weeks[0]['week_key']
    selected_week = next((w for w in weeks if w['week_key'] == selected_week_key), weeks[0])

    if request.method == 'POST':
        class_id = request.POST.get('class_id')
        cls = get_object_or_404(GymClass, pk=class_id, gym=gym)
        c1_id = request.POST.get('coach_1') or None
        c2_id = request.POST.get('coach_2') or None

        allowed_users = set(
            User.objects.filter(
                gym_memberships__gym=gym,
                gym_memberships__status=GymMembership.STATUS_ACTIVE,
            ).values_list('id', flat=True)
        )
        c1 = int(c1_id) if c1_id and int(c1_id) in allowed_users else None
        c2 = int(c2_id) if c2_id and int(c2_id) in allowed_users else None

        if c1 and c2 and c1 == c2:
            messages.error(request, 'Coach 1 and Coach 2 cannot be the same coach.')
        else:
            cls.coach_1_id = c1
            cls.coach_2_id = c2
            cls.coach_1_open_to_release = False
            cls.coach_2_open_to_release = False
            cls.released_by_1 = None
            cls.released_by_2 = None
            cls.save(
                update_fields=[
                    'coach_1',
                    'coach_2',
                    'coach_1_open_to_release',
                    'coach_2_open_to_release',
                    'released_by_1',
                    'released_by_2',
                    'updated_at',
                ]
            )
            ScheduleAuditLog.objects.create(
                gym=gym,
                actor=request.user,
                action=ScheduleAuditLog.ACTION_OVERRIDE,
                summary=f'Admin updated coach assignments for {cls}',
            )
            messages.success(request, f'Updated coach assignments for {cls}.')
        return redirect(f'{request.path}?week={selected_week["week_key"]}')

    week_classes = GymClass.objects.filter(gym=gym, week_start=selected_week['week_start']).select_related('coach_1', 'coach_2')
    coaches = User.objects.filter(
        gym_memberships__gym=gym,
        gym_memberships__status=GymMembership.STATUS_ACTIVE,
    ).order_by('first_name', 'username')

    return render(
        request,
        'gyms/admin_classes.html',
        {
            'active_view': 'gym_admin',
            'is_owner': True,
            'gym': gym,
            'weeks': weeks,
            'selected_week': selected_week,
            'week_classes': week_classes,
            'coaches': coaches,
        },
    )


@login_required
@gym_admin_required
def gym_admin_branding_view(request, gym_slug=None):
    gym = request.gym
    branding, _ = GymBranding.objects.get_or_create(gym=gym, defaults={'app_title': gym.name})
    config, _ = GymConfiguration.objects.get_or_create(gym=gym)

    if request.method == 'POST':
        b_form = GymBrandingForm(request.POST, instance=branding, prefix='brand')
        c_form = GymConfigurationForm(request.POST, instance=config, prefix='cfg')
        if b_form.is_valid() and c_form.is_valid():
            b_form.save()
            c_form.save()
            messages.success(request, 'Updated gym branding and scheduling settings.')
            return redirect(request.path)
    else:
        b_form = GymBrandingForm(instance=branding, prefix='brand')
        c_form = GymConfigurationForm(instance=config, prefix='cfg')

    return render(
        request,
        'gyms/admin_branding.html',
        {
            'active_view': 'gym_admin',
            'is_owner': True,
            'gym': gym,
            'b_form': b_form,
            'c_form': c_form,
        },
    )
