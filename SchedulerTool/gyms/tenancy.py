from contextlib import contextmanager

from django.conf import settings
from django.db import connection

from .models import Gym, GymMembership

PILOT_GYM_SLUG = 'f45-oak-and-broadway'
SESSION_ACTIVE_GYM_KEY = 'active_gym_slug'


def set_rls_context(gym_id=None, bypass=False):
    """Set PostgreSQL session variables for Row-Level Security (no-op on SQLite)."""
    if connection.vendor != 'postgresql':
        return
    gym_val = str(gym_id) if gym_id is not None else ''
    bypass_val = 'on' if bypass else 'off'
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config('app.current_gym_id', %s, false)", [gym_val])
        cursor.execute("SELECT set_config('app.rls_bypass', %s, false)", [bypass_val])


def clear_rls_context():
    """Reset PostgreSQL RLS session variables to prevent connection-pool leakage."""
    set_rls_context(gym_id=None, bypass=False)


@contextmanager
def rls_context(gym_id=None, bypass=False):
    """Context manager that scopes PostgreSQL RLS for a block and resets on exit."""
    set_rls_context(gym_id=gym_id, bypass=bypass)
    try:
        yield
    finally:
        clear_rls_context()


def get_user_active_memberships(user):
    """Return active gym memberships for operational gyms for this authenticated user."""
    if not user or not user.is_authenticated:
        return GymMembership.objects.none()
    return (
        GymMembership.objects.select_related('gym', 'gym__branding', 'gym__configuration')
        .filter(
            user=user,
            status=GymMembership.STATUS_ACTIVE,
            gym__status=Gym.STATUS_ACTIVE,
        )
        .order_by('gym__name')
    )


def get_default_gym_for_user(user, preferred_slug=None):
    """Resolve the active Gym and GymMembership for a user from server-side records."""
    if not user or not user.is_authenticated:
        return None, None

    if preferred_slug:
        preferred = (
            GymMembership.objects.select_related('gym', 'gym__branding', 'gym__configuration')
            .filter(user=user, gym__slug=preferred_slug, status=GymMembership.STATUS_ACTIVE)
            .first()
        )
        if preferred is not None:
            return preferred.gym, preferred

    memberships = list(get_user_active_memberships(user))
    if memberships:
        return memberships[0].gym, memberships[0]

    any_membership = (
        GymMembership.objects.select_related('gym', 'gym__branding', 'gym__configuration')
        .filter(user=user, status=GymMembership.STATUS_ACTIVE)
        .order_by('gym__name')
        .first()
    )
    if any_membership is not None:
        return any_membership.gym, any_membership

    return None, None


def get_gym_and_membership(user, gym_slug):
    """Resolve an explicit gym by slug and verify the user's server-side membership."""
    gym = (
        Gym.objects.select_related('branding', 'configuration', 'subscription')
        .filter(slug=gym_slug)
        .first()
    )
    if gym is None:
        return None, None
    if not user or not user.is_authenticated:
        return gym, None
    membership = (
        GymMembership.objects.select_related('gym', 'user')
        .filter(gym=gym, user=user, status=GymMembership.STATUS_ACTIVE)
        .first()
    )
    return gym, membership


class TenantContextMiddleware:
    """
    Sets request.gym / request.gym_membership for tenant-scoped requests
    and safely clears PostgreSQL RLS session state at the end of every request.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.gym = None
        request.gym_membership = None
        clear_rls_context()
        try:
            user = getattr(request, 'user', None)
            if user and user.is_authenticated:
                if request.path.startswith('/platform/'):
                    raw = getattr(settings, 'PLATFORM_ADMIN_EMAIL', 'vanessa.gibeault@gmail.com,murphymiu@gmail.com')
                    allowed_emails = {e.strip().lower() for e in raw.split(',') if e.strip()}
                    if user.is_superuser and (user.email or '').strip().lower() in allowed_emails:
                        set_rls_context(gym_id=None, bypass=True)
                elif request.path.startswith('/admin/'):
                    if user.is_superuser:
                        set_rls_context(gym_id=None, bypass=True)
                elif request.path.startswith('/g/'):
                    parts = [p for p in request.path.split('/') if p]
                    if len(parts) >= 2 and parts[0] == 'g':
                        gym, membership = get_gym_and_membership(user, parts[1])
                        request.gym = gym
                        request.gym_membership = membership
                        if gym is not None and membership is not None:
                            request.session[SESSION_ACTIVE_GYM_KEY] = gym.slug
                            set_rls_context(gym_id=gym.id, bypass=False)
                else:
                    preferred_slug = request.session.get(SESSION_ACTIVE_GYM_KEY)
                    gym, membership = get_default_gym_for_user(user, preferred_slug=preferred_slug)
                    if gym is not None:
                        request.gym = gym
                        request.gym_membership = membership
                        set_rls_context(gym_id=gym.id, bypass=False)
            return self.get_response(request)
        finally:
            clear_rls_context()


def render_for_gym(request, template_name, context=None, status=None):
    """Render a gym-specific template override (templates/<gym_slug_underscored>/<template_name>) if present."""
    from django.http import HttpResponse
    from django.template import loader

    gym = getattr(request, 'gym', None)
    candidates = [template_name]
    if gym is not None and getattr(gym, 'slug', ''):
        ns = gym.slug.replace('-', '_')
        candidates = [f'{ns}/{template_name}', template_name]
    tmpl = loader.select_template(candidates)
    return HttpResponse(tmpl.render(context or {}, request), status=status)
