from django.conf import settings

from .models import Gym, GymBranding
from .tenancy import get_user_active_memberships


def _badge_for_title(title):
    words = [w for w in (title or '').replace('&', ' ').split() if w]
    if not words:
        return 'GS'
    if len(words) == 1:
        return words[0][:3].upper()
    return ''.join(w[0] for w in words[:3]).upper()


def gym_branding(request):
    """Inject dynamic white-label branding and authorized workspace switcher list into templates."""
    gym = getattr(request, 'gym', None)
    if gym is None:
        preview_slug = request.GET.get('gym', '').strip()
        if preview_slug:
            gym = Gym.objects.select_related('branding').filter(slug=preview_slug).first()

    branding = getattr(gym, 'branding', None) if gym is not None else None
    if gym is not None and branding is not None:
        app_title = branding.app_title or gym.name
        badge_text = 'O&B' if 'O&B' in app_title.upper() else _badge_for_title(app_title)
        brand = {
            'gym_name': gym.name,
            'gym_slug': gym.slug,
            'app_title': app_title,
            'tagline': branding.tagline or gym.name,
            'logo_url': branding.logo_url or '',
            'primary_color': branding.primary_color or '#1e293b',
            'secondary_color': branding.secondary_color or '#0f172a',
            'accent_color': branding.accent_color or '#2563eb',
            'badge_text': badge_text,
        }
    elif gym is not None:
        brand = {
            'gym_name': gym.name,
            'gym_slug': gym.slug,
            'app_title': gym.name,
            'tagline': 'COACH COVERAGE',
            'logo_url': '',
            'primary_color': '#1e293b',
            'secondary_color': '#0f172a',
            'accent_color': '#2563eb',
            'badge_text': _badge_for_title(gym.name),
        }
    else:
        brand = {
            'gym_name': 'Spotter',
            'gym_slug': '',
            'app_title': 'Spotter',
            'tagline': 'Your team, in sync.',
            'logo_url': '',
            'primary_color': '#1e293b',
            'secondary_color': '#0f172a',
            'accent_color': '#2563eb',
            'badge_text': 'SP',
        }

    user_memberships = []
    is_platform_owner = False
    user = getattr(request, 'user', None)
    if user and user.is_authenticated:
        user_memberships = list(get_user_active_memberships(user))
        raw = getattr(settings, 'PLATFORM_ADMIN_EMAIL', 'vanessa.gibeault@gmail.com,murphymiu@gmail.com')
        allowed_emails = {e.strip().lower() for e in raw.split(',') if e.strip()}
        is_platform_owner = bool(
            user.is_active and user.is_superuser and (user.email or '').strip().lower() in allowed_emails
        )

    return {
        'brand': brand,
        'user_memberships': user_memberships,
        'is_platform_owner': is_platform_owner,
    }
