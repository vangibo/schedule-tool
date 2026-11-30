import json
import logging
import urllib.error
import urllib.request

from django.conf import settings
from django.contrib.auth.models import User
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def _send_resend_email(to_emails, subject, text_body, html_body):
    resend_key = getattr(settings, 'RESEND_API_KEY', '')
    if not settings.DEBUG and resend_key:
        payload = json.dumps(
            {
                'from': getattr(settings, 'RESEND_FROM_EMAIL', 'O&B Scheduler <onboarding@resend.dev>'),
                'to': to_emails,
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
            },
            method='POST',
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return 200 <= resp.status < 300
        except urllib.error.URLError as exc:
            logger.warning('Resend coverage alert failed: %s', exc)
            return False

    send_mail(
        subject=subject,
        message=text_body,
        from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@obscheduler.local'),
        recipient_list=to_emails,
        fail_silently=True,
    )
    return True


def _send_whatsapp_group_alert(event_type, message_text, summary):
    webhook_url = getattr(settings, 'WHATSAPP_GROUP_WEBHOOK_URL', '').strip()
    if not webhook_url:
        return False

    payload_data = {
        'event': event_type,
        'body': message_text,
        'message': message_text,
        'summary': summary,
    }
    group_id = getattr(settings, 'WHATSAPP_GROUP_ID', '').strip()
    if group_id:
        payload_data['to'] = group_id

    headers = {'Content-Type': 'application/json'}
    token = getattr(settings, 'WHATSAPP_WEBHOOK_TOKEN', '').strip()
    if token:
        headers['Authorization'] = f'Bearer {token}'

    req = urllib.request.Request(
        webhook_url,
        data=json.dumps(payload_data).encode('utf-8'),
        headers=headers,
        method='POST',
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return 200 <= resp.status < 300
    except urllib.error.URLError as exc:
        logger.warning('WhatsApp group webhook failed: %s', exc)
        return False


def notify_coverage_event(event_type, gym_class, actor, slot_index, summary):
    """Send coverage alerts via Email (Resend/Console) and WhatsApp Group webhook."""
    actor_name = actor.first_name or actor.username.capitalize()
    class_label = str(gym_class)
    pos_label = f'Position {slot_index + 1}'

    if event_type == 'release':
        subject = f'[O&B Scheduler] Coverage Needed: {class_label}'
        wa_message = (
            f'🟡 *Coverage Needed (O&B Scheduler)*\n'
            f'{actor_name} released {pos_label} for *{class_label}*.\n'
            f'Status: {gym_class.status_label}'
        )
    else:
        subject = f'[O&B Scheduler] Class Covered: {class_label}'
        wa_message = (
            f'🟢 *Coverage Claimed (O&B Scheduler)*\n'
            f'{actor_name} claimed {pos_label} for *{class_label}*.\n'
            f'Status: {gym_class.status_label}'
        )

    text_body = (
        f'{summary}\n'
        f'Class: {class_label}\n'
        f'Current Status: {gym_class.status_label}\n'
    )
    html_body = (
        f'<p><strong>{summary}</strong></p>'
        f'<p>Class: {class_label}<br>'
        f'Current Status: <strong>{gym_class.status_label}</strong></p>'
    )

    if getattr(settings, 'COVERAGE_EMAIL_ALERTS', True):
        recipients = list(
            User.objects.filter(is_active=True, profile__is_approved=True)
            .exclude(email='')
            .values_list('email', flat=True)
            .distinct()
        )
        if recipients:
            _send_resend_email(recipients, subject, text_body, html_body)

    _send_whatsapp_group_alert(event_type, wa_message, summary)
