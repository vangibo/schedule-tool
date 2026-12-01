import json
import logging
import urllib.error
import urllib.request
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from django.utils.text import slugify

from gyms.models import (
    ClassCategory,
    Gym,
    GymBranding,
    GymConfiguration,
    GymInvitation,
    GymLocation,
    GymMembership,
    GymSubscription,
)

logger = logging.getLogger(__name__)

PLAN_DEFAULT_PRICES_CENTS = {
    GymSubscription.PLAN_PILOT: 0,
    GymSubscription.PLAN_STARTER: 7900,
    GymSubscription.PLAN_GROWTH: 14900,
    GymSubscription.PLAN_ENTERPRISE: 29900,
}


def generate_unique_gym_slug(name):
    base = slugify(name)[:68] or 'gym'
    candidate = base
    counter = 2
    while Gym.objects.filter(slug=candidate).exists():
        candidate = f'{base}-{counter}'
        counter += 1
    return candidate


def get_platform_metrics():
    now = timezone.now()
    thirty_days_ago = now - timedelta(days=30)

    total_gyms = Gym.objects.count()
    active_gyms = Gym.objects.filter(status=Gym.STATUS_ACTIVE).count()
    suspended_gyms = Gym.objects.filter(status=Gym.STATUS_SUSPENDED).count()
    pending_gyms = Gym.objects.filter(status=Gym.STATUS_PENDING_SETUP).count()
    new_gyms_30d = Gym.objects.filter(created_at__gte=thirty_days_ago).count()

    total_coaches = (
        GymMembership.objects.filter(
            role=GymMembership.ROLE_COACH,
            status=GymMembership.STATUS_ACTIVE,
        )
        .values('user_id')
        .distinct()
        .count()
    )
    total_active_users = User.objects.filter(is_active=True).count()

    mrr_cents = (
        GymSubscription.objects.filter(
            status__in=[GymSubscription.STATUS_ACTIVE, GymSubscription.STATUS_TRIAL],
            gym__status=Gym.STATUS_ACTIVE,
        ).aggregate(total=Sum('monthly_price_cents'))['total']
        or 0
    )

    return {
        'total_gyms': total_gyms,
        'active_gyms': active_gyms,
        'suspended_gyms': suspended_gyms,
        'pending_gyms': pending_gyms,
        'new_gyms_30d': new_gyms_30d,
        'total_coaches': total_coaches,
        'total_active_users': total_active_users,
        'mrr_dollars': mrr_cents / 100.0,
    }


def send_invitation_email(invitation, invite_url):
    """Send an onboarding invitation email via Resend (prod) or Django console/locmem (dev/test)."""
    app_title = getattr(invitation.gym, 'branding', None)
    brand_name = app_title.app_title if app_title else invitation.gym.name
    subject = f'You are invited to manage {invitation.gym.name} on {brand_name}'
    recipient_name = invitation.first_name or invitation.email
    text_body = (
        f'Hi {recipient_name},\n\n'
        f'You have been invited as {invitation.get_role_display()} for {invitation.gym.name}.\n'
        f'Accept your invitation and set up your login credentials here:\n{invite_url}\n\n'
        f'This link expires in 7 days.'
    )
    html_body = (
        f'<p>Hi {recipient_name},</p>'
        f'<p>You have been invited as <strong>{invitation.get_role_display()}</strong> for <strong>{invitation.gym.name}</strong>.</p>'
        f'<p><a href="{invite_url}">Accept Invitation &amp; Set Password</a></p>'
        f'<p>This invitation expires in 7 days.</p>'
    )

    resend_key = getattr(settings, 'RESEND_API_KEY', '')
    if not settings.DEBUG and resend_key:
        payload = json.dumps(
            {
                'from': getattr(settings, 'RESEND_FROM_EMAIL', 'Scheduler Platform <onboarding@resend.dev>'),
                'to': [invitation.email],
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
                if 200 <= resp.status < 300:
                    return True, None
                return False, f'HTTP {resp.status}'
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode('utf-8', errors='replace')
            logger.warning('Resend invitation email failed for %s (%s): %s', invitation.email, exc.code, err_body)
            return False, f'Resend {exc.code}: {err_body[:120]}'
        except urllib.error.URLError as exc:
            logger.warning('Resend invitation email failed for %s: %s', invitation.email, exc)
            return False, str(exc)

    send_mail(
        subject=subject,
        message=text_body,
        from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@scheduler.local'),
        recipient_list=[invitation.email],
        fail_silently=True,
    )
    return True, None


@transaction.atomic
def onboard_new_gym(cleaned_data, invited_by=None, invite_url_builder=None):
    """Atomically provision a new Gym, branding, config, location, categories, subscription, and admin invite."""
    slug = generate_unique_gym_slug(cleaned_data['name'])
    gym = Gym.objects.create(
        slug=slug,
        name=cleaned_data['name'].strip(),
        status=cleaned_data['initial_status'],
        contact_email=cleaned_data['contact_email'].strip().lower(),
        phone_number=cleaned_data['phone_number'].strip(),
        website=cleaned_data.get('website', '').strip(),
        country=cleaned_data['country'].strip(),
        province_state=cleaned_data['province_state'].strip(),
        city=cleaned_data['city'].strip(),
        address=cleaned_data['address'].strip(),
        postal_code=cleaned_data['postal_code'].strip(),
    )

    GymBranding.objects.create(
        gym=gym,
        app_title=(cleaned_data.get('app_title') or cleaned_data['name']).strip(),
        tagline=(cleaned_data.get('tagline') or f"{cleaned_data['name'].upper()} · COACH COVERAGE").strip(),
        primary_color=cleaned_data.get('primary_color') or '#1e293b',
        secondary_color=cleaned_data.get('secondary_color') or '#0f172a',
        accent_color=cleaned_data.get('accent_color') or '#2563eb',
    )

    raw_categories = cleaned_data.get('default_class_categories', '')
    categories = [c.strip() for c in raw_categories.split(',') if c.strip()]

    GymConfiguration.objects.create(
        gym=gym,
        timezone=cleaned_data['timezone'],
        location_count=cleaned_data['location_count'],
        default_coaches_per_class=cleaned_data['default_coaches_per_class'],
        enable_shift_releases=cleaned_data['enable_shift_releases'],
        enable_shift_claims=cleaned_data['enable_shift_claims'],
        require_claim_approval=cleaned_data['require_claim_approval'],
        min_release_notice_hours=cleaned_data['min_release_notice_hours'],
        operating_hours={'summary': cleaned_data.get('operating_hours', 'Mon–Fri 5:30 AM – 7:30 PM, Sat–Sun 7:30 AM – 12:30 PM')},
        default_class_categories=categories,
    )

    GymLocation.objects.create(
        gym=gym,
        name=f'{gym.name} Main Studio',
        address=gym.address,
        is_primary=True,
        is_active=True,
    )

    for cat_name in categories:
        ClassCategory.objects.create(
            gym=gym,
            name=cat_name,
            color=cleaned_data.get('accent_color') or '#2563eb',
        )

    plan = cleaned_data['subscription_plan']
    price_cents = cleaned_data.get('monthly_price_cents')
    if price_cents is None:
        price_cents = PLAN_DEFAULT_PRICES_CENTS.get(plan, 7900)

    GymSubscription.objects.create(
        gym=gym,
        plan=plan,
        status=cleaned_data['subscription_status'],
        monthly_price_cents=price_cents,
    )

    invitation = GymInvitation.create_invitation(
        gym=gym,
        email=cleaned_data['admin_email'],
        role=GymMembership.ROLE_ADMIN,
        first_name=cleaned_data['admin_first_name'],
        last_name=cleaned_data['admin_last_name'],
        phone_number=cleaned_data.get('admin_phone', ''),
        invited_by=invited_by,
    )

    invite_url = invite_url_builder(invitation) if invite_url_builder else f'/accounts/invite/{invitation.token}/'
    send_invitation_email(invitation, invite_url)

    return gym, invitation
