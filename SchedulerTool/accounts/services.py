import json
import urllib.error
import urllib.request
from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from gyms.models import Gym, GymMembership
from .models import CoachProfile, LoginToken

COACH_COLOR_PALETTE = [
    '#2f6f1b',
    '#16a34a',
    '#d946ef',
    '#ca8a04',
    '#0891b2',
    '#c26d5a',
    '#4f7cac',
    '#0d9488',
    '#d97706',
]


def _pick_coach_color():
    count = CoachProfile.objects.filter(role=CoachProfile.ROLE_COACH).count()
    return COACH_COLOR_PALETTE[count % len(COACH_COLOR_PALETTE)]


def is_user_approved(user):
    if not user or not user.is_authenticated and not getattr(user, 'pk', None):
        return False
    if user.is_superuser:
        return True
    if GymMembership.objects.filter(
        user=user,
        status=GymMembership.STATUS_ACTIVE,
        gym__status=Gym.STATUS_ACTIVE,
    ).exists():
        return True
    profile = getattr(user, 'profile', None)
    return profile is not None and profile.is_account_approved


@transaction.atomic
def accept_gym_invitation(invitation, username=None, password=None, existing_user=None):
    """Accept a valid GymInvitation without creating duplicate User identities."""
    if not invitation.is_valid:
        return None, 'This invitation link has expired or has already been used.'

    gym = invitation.gym
    user = existing_user or User.objects.filter(email__iexact=invitation.email).first()

    if user is None:
        clean_username = (username or '').strip()
        if not clean_username:
            return None, 'Please choose a username.'
        if User.objects.filter(username__iexact=clean_username).exists():
            return None, f'Username "{clean_username}" is already taken.'
        try:
            validate_password(password)
        except ValidationError as exc:
            return None, ' '.join(exc.messages)

        user = User.objects.create_user(
            username=clean_username,
            email=invitation.email,
            password=password,
            first_name=invitation.first_name,
            last_name=invitation.last_name,
        )
        CoachProfile.objects.get_or_create(
            user=user,
            defaults={
                'role': CoachProfile.ROLE_OWNER if invitation.role == GymMembership.ROLE_ADMIN else CoachProfile.ROLE_COACH,
                'color': _pick_coach_color(),
                'phone_number': invitation.phone_number,
                'is_approved': True,
            },
        )

    has_primary = GymMembership.objects.filter(
        gym=gym,
        role=GymMembership.ROLE_ADMIN,
        is_primary_admin=True,
    ).exists()

    GymMembership.objects.update_or_create(
        gym=gym,
        user=user,
        defaults={
            'role': invitation.role,
            'status': GymMembership.STATUS_ACTIVE,
            'is_primary_admin': (invitation.role == GymMembership.ROLE_ADMIN and not has_primary),
            'coach_color': _pick_coach_color(),
            'phone_number': invitation.phone_number,
        },
    )

    invitation.accepted_at = timezone.now()
    invitation.save(update_fields=['accepted_at'])

    if gym.status == Gym.STATUS_PENDING_SETUP and invitation.role == GymMembership.ROLE_ADMIN:
        gym.status = Gym.STATUS_ACTIVE
        gym.save(update_fields=['status', 'updated_at'])

    return user, None


@transaction.atomic
def register_coach_account(username, email, password, phone_number='', gym_slug=''):
    """Create a pending User + CoachProfile + Coach GymMembership from the login page."""
    clean_username = username.strip()
    clean_email = email.strip().lower()
    clean_phone = phone_number.strip()

    if not clean_username:
        return None, 'Please choose a username.'
    if User.objects.filter(username__iexact=clean_username).exists():
        return None, 'That username is already taken. Please choose another.'
    if User.objects.filter(email__iexact=clean_email).exists():
        return None, 'An account with this email already exists. Please sign in instead.'

    first_name = clean_username[:30].capitalize()
    color = _pick_coach_color()
    user = User.objects.create_user(
        username=clean_username,
        email=clean_email,
        password=password,
        first_name=first_name,
    )
    CoachProfile.objects.create(
        user=user,
        role=CoachProfile.ROLE_COACH,
        color=color,
        phone_number=clean_phone,
        is_approved=False,
    )

    gym = None
    if gym_slug:
        gym = Gym.objects.filter(slug=gym_slug, status=Gym.STATUS_ACTIVE).first()
    if gym is None:
        gym = Gym.objects.filter(slug='f45-oak-and-broadway', status=Gym.STATUS_ACTIVE).first() or Gym.objects.filter(status=Gym.STATUS_ACTIVE).first()
    if gym is not None:
        GymMembership.objects.get_or_create(
            gym=gym,
            user=user,
            defaults={
                'role': GymMembership.ROLE_COACH,
                'status': GymMembership.STATUS_INVITED,
                'coach_color': color,
                'phone_number': clean_phone,
            },
        )
    return user, None


@transaction.atomic
def get_or_create_coach_by_email(email, password=None):
    """Find an existing user by email/username, or auto-create a pending User + CoachProfile."""
    normalized = email.strip().lower()
    user = (
        User.objects.filter(email__iexact=normalized).first()
        or User.objects.filter(username__iexact=normalized).first()
    )
    if user is not None:
        if not hasattr(user, 'profile'):
            CoachProfile.objects.create(
                user=user,
                role=CoachProfile.ROLE_OWNER if user.is_superuser else CoachProfile.ROLE_COACH,
                color='#1e3a5f' if user.is_superuser else _pick_coach_color(),
                is_approved=user.is_superuser,
            )
        return user, False

    first_name = normalized.split('@')[0].split('.')[0].capitalize()[:30]
    user = User.objects.create_user(
        username=normalized,
        email=normalized,
        password=password or None,
        first_name=first_name,
    )
    CoachProfile.objects.create(
        user=user,
        role=CoachProfile.ROLE_COACH,
        color=_pick_coach_color(),
        is_approved=False,
    )
    return user, True


def send_auth_email(to_email, verify_url):
    """Send 15-minute single-use login link via Resend in production or terminal in local dev."""
    subject = 'Your O&B Scheduler Sign-In Link (Expires in 15 Minutes)'
    text_body = (
        'Click the single-use link below to sign in to O&B Scheduler.\n'
        'This link expires in 15 minutes and can only be used once.\n\n'
        f'{verify_url}\n'
    )
    html_body = (
        '<p>Click the single-use link below to sign in to <strong>O&amp;B Scheduler</strong>.</p>'
        '<p>This link expires in <strong>15 minutes</strong> and can only be used once.</p>'
        f'<p><a href="{verify_url}">Sign in to O&amp;B Scheduler</a></p>'
        f'<p style="color:#64748b;font-size:12px;">Or copy this link: {verify_url}</p>'
    )

    resend_key = getattr(settings, 'RESEND_API_KEY', '')
    if not settings.DEBUG and resend_key:
        payload = json.dumps(
            {
                'from': getattr(settings, 'RESEND_FROM_EMAIL', 'O&B Scheduler <onboarding@resend.dev>'),
                'to': [to_email],
                'subject': subject,
                'text': text_body,
                'html': html_body,
            }
        ).encode('utf-8')
        req = urllib.request.Request(
            'https://api.resend.com/emails',
            data=payload,
            headers={
                'Authorization': f'Bearer {resend_key}',
                'Content-Type': 'application/json',
                'User-Agent': 'OBScheduler/1.0',
            },
            method='POST',
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return 200 <= resp.status < 300, None
        except urllib.error.URLError as exc:
            return False, f'Resend email error: {exc}'

    # Local development: prints email to terminal via Django Console EmailBackend
    send_mail(
        subject=subject,
        message=text_body,
        from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@obscheduler.local'),
        recipient_list=[to_email],
        fail_silently=False,
    )
    return True, None


def issue_login_token(request, user):
    """Generate a single-use 15-minute token and email the verification link."""
    token_obj = LoginToken.generate_for_user(user, ttl_minutes=15)
    verify_path = reverse('accounts:verify_token', kwargs={'token': token_obj.token})
    verify_url = request.build_absolute_uri(verify_path)
    recipient = user.email or user.username
    return send_auth_email(recipient, verify_url)


@transaction.atomic
def consume_login_token(token_str):
    """Validate and consume a single-use token. Returns (user, error_message)."""
    token_obj = LoginToken.objects.select_for_update().select_related('user').filter(token=token_str).first()
    if token_obj is None:
        return None, 'Invalid sign-in link.'
    if token_obj.is_used:
        return None, 'This sign-in link has already been used. Please request a new one.'
    if token_obj.is_expired:
        return None, 'This sign-in link has expired (15-minute limit). Please request a new one.'
    if not is_user_approved(token_obj.user):
        return None, 'Your account is pending approval by the gym owner/admin.'

    token_obj.used_at = timezone.now()
    token_obj.save(update_fields=['used_at'])
    return token_obj.user, None
