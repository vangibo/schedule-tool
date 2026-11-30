import json
import logging
import urllib.error
import urllib.request

from django.conf import settings
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.db.models import Q

from accounts.models import CoachProfile

logger = logging.getLogger(__name__)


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


def notify_coverage_event(event_type, gym_class, actor, slot_index, summary):
    """Send email coverage alerts via Resend (production) or terminal (local dev)."""
    if not getattr(settings, 'COVERAGE_EMAIL_ALERTS', True):
        return

    class_label = str(gym_class)
    if event_type == 'release':
        subject = f'[O&B Scheduler] Coverage Needed: {class_label}'
    else:
        subject = f'[O&B Scheduler] Class Covered: {class_label}'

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

    recipients = list(
        User.objects.filter(is_active=True)
        .filter(Q(is_superuser=True) | Q(profile__role=CoachProfile.ROLE_OWNER) | Q(profile__is_approved=True))
        .exclude(email='')
        .values_list('email', flat=True)
        .distinct()
    )
    if recipients:
        _send_resend_email(recipients, subject, text_body, html_body)
