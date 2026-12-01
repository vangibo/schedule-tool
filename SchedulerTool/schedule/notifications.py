import json
import logging
import urllib.error
import urllib.request

from django.conf import settings
from django.contrib.auth.models import User
from django.core.mail import send_mail

from gyms.models import GymMembership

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


def notify_coverage_event(event_type, gym_class, actor, slot_index, summary, schedule_url=None):
    """Send email coverage alerts only when a class is released."""
    if event_type != 'release' or not getattr(settings, 'COVERAGE_EMAIL_ALERTS', True):
        return

    actor_name = actor.first_name or actor.username.capitalize()
    date_str = gym_class.date.strftime('%a, %b ') + str(gym_class.date.day)
    time_str = gym_class.time_label
    live_url = schedule_url or 'https://schedule-tool-production-a6ac197a.up.railway.app/schedule/'

    gym = gym_class.gym
    branding = getattr(gym, 'branding', None)
    app_title = branding.app_title if branding else gym.name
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
