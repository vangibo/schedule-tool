from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from gyms.models import Gym, GymMembership, GymSubscription
from gyms.tenancy import rls_context

from .forms import GymEditForm, GymOnboardingForm, GymSubscriptionForm
from .services import get_platform_metrics, onboard_new_gym


def is_platform_admin(user):
    """Only designated Spotter platform owner emails (with superuser status) may access Spotter."""
    if not user or not user.is_authenticated or not user.is_active or not user.is_superuser:
        return False
    raw = getattr(settings, 'PLATFORM_ADMIN_EMAIL', 'vanessa.gibeault@gmail.com,murphymiu@gmail.com')
    allowed_emails = {e.strip().lower() for e in raw.split(',') if e.strip()}
    return (user.email or '').strip().lower() in allowed_emails


def platform_admin_required(view_func):
    """Strict guard: only the Spotter Platform Administrator may access."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not is_platform_admin(request.user):
            return HttpResponseForbidden('Spotter Platform Administrator access is restricted.')
        with rls_context(gym_id=None, bypass=True):
            return view_func(request, *args, **kwargs)

    return _wrapped


@login_required
@platform_admin_required
def platform_overview_view(request):
    metrics = get_platform_metrics()
    recent_gyms = (
        Gym.objects.select_related('subscription', 'branding', 'configuration')
        .prefetch_related('memberships__user')
        .order_by('-created_at')[:8]
    )
    return render(
        request,
        'platform_dashboard/overview.html',
        {
            'active_tab': 'overview',
            'metrics': metrics,
            'recent_gyms': recent_gyms,
        },
    )


@login_required
@platform_admin_required
def platform_gyms_list_view(request):
    q = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', 'all')
    plan_filter = request.GET.get('plan', 'all')
    sort_by = request.GET.get('sort', '-created_at')

    allowed_sorts = {
        'name': 'name',
        '-name': '-name',
        'created_at': 'created_at',
        '-created_at': '-created_at',
        'status': 'status',
    }
    order_field = allowed_sorts.get(sort_by, '-created_at')

    gyms_qs = (
        Gym.objects.select_related('subscription', 'branding', 'configuration')
        .prefetch_related('memberships__user')
        .annotate(
            active_members_count=Count(
                'memberships',
                filter=Q(memberships__status=GymMembership.STATUS_ACTIVE),
                distinct=True,
            )
        )
    )

    if q:
        gyms_qs = gyms_qs.filter(
            Q(name__icontains=q)
            | Q(slug__icontains=q)
            | Q(contact_email__icontains=q)
            | Q(city__icontains=q)
        )
    if status_filter != 'all':
        gyms_qs = gyms_qs.filter(status=status_filter)
    if plan_filter != 'all':
        gyms_qs = gyms_qs.filter(subscription__plan=plan_filter)

    gyms_list = list(gyms_qs.order_by(order_field))

    return render(
        request,
        'platform_dashboard/gyms_list.html',
        {
            'active_tab': 'gyms',
            'gyms_list': gyms_list,
            'q': q,
            'status_filter': status_filter,
            'plan_filter': plan_filter,
            'sort_by': sort_by,
            'status_choices': Gym.STATUS_CHOICES,
            'plan_choices': GymSubscription.PLAN_CHOICES,
        },
    )


@login_required
@platform_admin_required
def platform_gym_create_view(request):
    if request.method == 'POST':
        form = GymOnboardingForm(request.POST)
        if form.is_valid():
            gym, invitation = onboard_new_gym(
                form.cleaned_data,
                invited_by=request.user,
                invite_url_builder=lambda inv: request.build_absolute_uri(f'/accounts/invite/{inv.token}/'),
            )
            messages.success(
                request,
                f'Onboarded "{gym.name}" (slug: {gym.slug}). Invitation generated for {invitation.email}.',
            )
            return redirect('platform_dashboard:gym_detail', gym_slug=gym.slug)
    else:
        form = GymOnboardingForm()

    return render(
        request,
        'platform_dashboard/gym_form.html',
        {
            'active_tab': 'gyms',
            'form': form,
        },
    )


@login_required
@platform_admin_required
def platform_gym_detail_view(request, gym_slug):
    gym = get_object_or_404(
        Gym.objects.select_related('branding', 'configuration', 'subscription')
        .prefetch_related('memberships__user', 'invitations', 'locations', 'class_categories'),
        slug=gym_slug,
    )
    return render(
        request,
        'platform_dashboard/gym_detail.html',
        {
            'active_tab': 'gyms',
            'gym': gym,
            'memberships': gym.memberships.select_related('user').all(),
            'invitations': gym.invitations.all()[:10],
        },
    )


@login_required
@platform_admin_required
def platform_gym_edit_view(request, gym_slug):
    gym = get_object_or_404(Gym, slug=gym_slug)
    if request.method == 'POST':
        form = GymEditForm(request.POST, instance=gym)
        if form.is_valid():
            form.save()
            messages.success(request, f'Updated business information for {gym.name}.')
            return redirect('platform_dashboard:gym_detail', gym_slug=gym.slug)
    else:
        form = GymEditForm(instance=gym)

    return render(
        request,
        'platform_dashboard/gym_edit.html',
        {
            'active_tab': 'gyms',
            'gym': gym,
            'form': form,
        },
    )


@login_required
@platform_admin_required
def platform_gym_subscription_view(request, gym_slug):
    gym = get_object_or_404(Gym.objects.select_related('subscription'), slug=gym_slug)
    subscription, _ = GymSubscription.objects.get_or_create(gym=gym)
    if request.method == 'POST':
        form = GymSubscriptionForm(request.POST, instance=subscription)
        if form.is_valid():
            form.save()
            messages.success(request, f'Updated subscription for {gym.name}.')
            return redirect('platform_dashboard:gym_detail', gym_slug=gym.slug)
    else:
        form = GymSubscriptionForm(instance=subscription)

    return render(
        request,
        'platform_dashboard/gym_subscription.html',
        {
            'active_tab': 'gyms',
            'gym': gym,
            'form': form,
        },
    )


@login_required
@platform_admin_required
@require_POST
def platform_gym_status_view(request, gym_slug):
    gym = get_object_or_404(Gym, slug=gym_slug)
    new_status = request.POST.get('status')
    valid_statuses = {choice[0] for choice in Gym.STATUS_CHOICES}
    if new_status not in valid_statuses:
        messages.error(request, 'Invalid gym account status.')
    else:
        gym.status = new_status
        gym.save(update_fields=['status', 'updated_at'])
        messages.success(request, f'{gym.name} status updated to {gym.get_status_display()}.')
    return redirect(request.POST.get('next') or reverse('platform_dashboard:gym_detail', args=[gym.slug]))


@login_required
@platform_admin_required
def platform_settings_view(request):
    metrics = get_platform_metrics()
    return render(
        request,
        'platform_dashboard/settings.html',
        {
            'active_tab': 'settings',
            'metrics': metrics,
        },
    )


@login_required
@platform_admin_required
def platform_topology_view(request):
    return render(
        request,
        'platform_dashboard/topology.html',
        {
            'active_tab': 'topology',
        },
    )


@login_required
@platform_admin_required
def api_network_topology_view(request):
    from .topology import get_cached_topology

    return JsonResponse(get_cached_topology(force_scan=False))


@login_required
@platform_admin_required
@require_POST
def api_network_scan_view(request):
    from .topology import get_cached_topology

    return JsonResponse(get_cached_topology(force_scan=True))
