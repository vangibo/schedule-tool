import base64
import json
import logging
import re
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings
from django.contrib.auth.models import User
from django.core.mail import send_mail

from gyms.models import GymMembership

logger = logging.getLogger(__name__)


def _normalize_phone_e164(raw_phone):
    """Normalize a stored phone number to E.164 (defaulting 10-digit numbers to +1)."""
    if not raw_phone:
        return ''
    cleaned = raw_phone.strip()
    if cleaned.startswith('whatsapp:'):
        cleaned = cleaned[len('whatsapp:'):].strip()
    has_plus = cleaned.startswith('+')
    digits = re.sub(r'\D', '', cleaned)
    if not digits:
        return ''
    if has_plus:
        return f'+{digits}' if len(digits) >= 10 else ''
    if len(digits) == 10:
        return f'+1{digits}'
    if len(digits) == 11 and digits.startswith('1'):
        return f'+{digits}'
    return f'+{digits}' if len(digits) >= 10 else ''


def _format_twilio_address(phone, use_whatsapp=False):
    if not phone:
        return ''
    if use_whatsapp and not phone.startswith('whatsapp:'):
        return f'whatsapp:{phone}'
    return phone


def _send_twilio_messages(to_phones, body):
    """Send 1-to-1 SMS or WhatsApp messages via Twilio's REST API."""
    account_sid = getattr(settings, 'TWILIO_ACCOUNT_SID', '')
    auth_token = getattr(settings, 'TWILIO_AUTH_TOKEN', '')
    from_number = getattr(settings, 'TWILIO_FROM_NUMBER', '')
    use_whatsapp = getattr(settings, 'TWILIO_WHATSAPP_ENABLED', False)

    if not account_sid or not auth_token or not from_number or not to_phones:
        return False

    from_addr = _format_twilio_address(from_number.strip(), use_whatsapp=use_whatsapp)
    url = f'https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json'
    auth_bytes = f'{account_sid}:{auth_token}'.encode('utf-8')
    auth_header = 'Basic ' + base64.b64encode(auth_bytes).decode('ascii')

    sent_any = False
    for phone in to_phones:
        to_addr = _format_twilio_address(phone, use_whatsapp=use_whatsapp)
        payload = urllib.parse.urlencode(
            {
                'From': from_addr,
                'To': to_addr,
                'Body': body,
            }
        ).encode('utf-8')
        req = urllib.request.Request(
            url,
            data=payload,
            headers={
                'Authorization': auth_header,
                'Content-Type': 'application/x-www-form-urlencoded',
                'User-Agent': 'SpotterScheduler/1.0',
            },
            method='POST',
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                if 200 <= resp.status < 300:
                    sent_any = True
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode('utf-8', errors='replace')
            logger.warning('Twilio coverage alert failed for %s (%s): %s', to_addr, exc.code, err_body)
        except urllib.error.URLError as exc:
            logger.warning('Twilio coverage alert failed for %s: %s', to_addr, exc)

    return sent_any


def send_coach_invite_sms(raw_phone, owner_name, gym_name, signup_url):
    """Send an SMS invitation to a prospective coach via Twilio."""
    normalized = _normalize_phone_e164(raw_phone)
    if not normalized:
        return False, 'Please enter a valid 10-digit or E.164 phone number.'

    account_sid = getattr(settings, 'TWILIO_ACCOUNT_SID', '')
    auth_token = getattr(settings, 'TWILIO_AUTH_TOKEN', '')
    from_number = getattr(settings, 'TWILIO_FROM_NUMBER', '')
    if not account_sid or not auth_token or not from_number:
        return False, 'Twilio SMS is not configured on this server.'

    body = (
        f'{owner_name} has invited you to join {gym_name} as a coach. '
        f'Sign up here to get access to the gym schedule: {signup_url}'
    )
    url = f'https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json'
    auth_bytes = f'{account_sid}:{auth_token}'.encode('utf-8')
    auth_header = 'Basic ' + base64.b64encode(auth_bytes).decode('ascii')
    payload = urllib.parse.urlencode(
        {
            'From': from_number.strip(),
            'To': normalized,
            'Body': body,
        }
    ).encode('utf-8')
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            'Authorization': auth_header,
            'Content-Type': 'application/x-www-form-urlencoded',
            'User-Agent': 'SpotterScheduler/1.0',
        },
        method='POST',
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            if 200 <= resp.status < 300:
                return True, normalized
            return False, f'Twilio returned status {resp.status}.'
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode('utf-8', errors='replace')
        logger.warning('Twilio coach invite failed for %s (%s): %s', normalized, exc.code, err_body)
        return False, f'Twilio SMS failed ({exc.code}).'
    except urllib.error.URLError as exc:
        logger.warning('Twilio coach invite failed for %s: %s', normalized, exc)
        return False, 'Could not reach Twilio SMS service.'


def _send_resend_email(to_emails, subject, text_body, html_body):
    resend_key = getattr(settings, 'RESEND_API_KEY', '')
    if not settings.DEBUG and resend_key:
        sent_any = False
        for recipient in to_emails:
            payload = json.dumps(
                {
                    'from': getattr(settings, 'RESEND_FROM_EMAIL', 'O&B Scheduler <onboarding@resend.dev>'),
                    'to': [recipient],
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
                        sent_any = True
            except urllib.error.HTTPError as exc:
                err_body = exc.read().decode('utf-8', errors='replace')
                logger.warning('Resend coverage alert failed for %s (%s): %s', recipient, exc.code, err_body)
            except urllib.error.URLError as exc:
                logger.warning('Resend coverage alert failed for %s: %s', recipient, exc)
        return sent_any

    send_mail(
        subject=subject,
        message=text_body,
        from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@obscheduler.local'),
        recipient_list=to_emails,
        fail_silently=True,
    )
    return True


def notify_coverage_event(event_type, gym_class, actor, slot_index, summary, schedule_url=None):
    """Send email and Twilio SMS/WhatsApp coverage alerts when a class is released."""
    if event_type != 'release':
        return

    actor_name = actor.first_name or actor.username.capitalize()
    date_str = gym_class.date.strftime('%a, %b ') + str(gym_class.date.day)
    time_str = gym_class.time_label
    live_url = schedule_url or 'https://schedule-tool-production-a6ac197a.up.railway.app/schedule/'

    gym = gym_class.gym
    branding = getattr(gym, 'branding', None)
    app_title = branding.app_title if branding else gym.name

    if getattr(settings, 'COVERAGE_EMAIL_ALERTS', True):
        subject = f'[{app_title}] Coverage Needed: {date_str} {time_str}'
        text_body = f'{actor_name} released the shift on {date_str} {time_str}. Click here to see live schedule: {live_url}'
        html_body = (
            f'<p>{actor_name} released the shift on <strong>{date_str} {time_str}</strong>.</p>'
            f'<p><a href="{live_url}">Click here to see live schedule</a></p>'
        )

        recipients = list(
            User.objects.filter(
                is_active=True,
                gym_memberships__gym=gym,
                gym_memberships__status=GymMembership.STATUS_ACTIVE,
            )
            .exclude(email='')
            .values_list('email', flat=True)
            .distinct()
        )
        if recipients:
            _send_resend_email(recipients, subject, text_body, html_body)

    if getattr(settings, 'COVERAGE_TEXT_ALERTS', True):
        raw_phones = (
            GymMembership.objects.filter(
                gym=gym,
                status=GymMembership.STATUS_ACTIVE,
                user__is_active=True,
            )
            .exclude(user=actor)
            .exclude(phone_number='')
            .values_list('phone_number', flat=True)
            .distinct()
        )
        normalized_phones = []
        seen = set()
        for raw_phone in raw_phones:
            norm = _normalize_phone_e164(raw_phone)
            if norm and norm not in seen:
                seen.add(norm)
                normalized_phones.append(norm)

        if normalized_phones:
            sms_body = (
                f'[{app_title}] Coverage Needed: {actor_name} released the shift on '
                f'{date_str} {time_str}. View live schedule: {live_url}'
            )
            _send_twilio_messages(normalized_phones, sms_body)
