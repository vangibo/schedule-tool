import base64
import logging
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings
from django.db.models import Q

from accounts.models import CoachProfile

logger = logging.getLogger(__name__)


def _send_twilio_sms(to_numbers, body):
    account_sid = getattr(settings, 'TWILIO_ACCOUNT_SID', '').strip()
    auth_token = getattr(settings, 'TWILIO_AUTH_TOKEN', '').strip()
    from_number = getattr(settings, 'TWILIO_FROM_NUMBER', '').strip()

    if settings.DEBUG or not (account_sid and auth_token and from_number):
        for number in to_numbers:
            print(f'[SMS -> {number}] {body}')
        return True

    url = f'https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json'
    creds = base64.b64encode(f'{account_sid}:{auth_token}'.encode('utf-8')).decode('ascii')
    sent_any = False

    for number in to_numbers:
        data = urllib.parse.urlencode(
            {
                'To': number,
                'From': from_number,
                'Body': body,
            }
        ).encode('utf-8')
        req = urllib.request.Request(
            url,
            data=data,
            headers={
                'Authorization': f'Basic {creds}',
                'Content-Type': 'application/x-www-form-urlencoded',
            },
            method='POST',
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                if 200 <= resp.status < 300:
                    sent_any = True
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode('utf-8', errors='replace')
            logger.warning('Twilio SMS failed for %s (%s): %s', number, exc.code, err_body)
        except urllib.error.URLError as exc:
            logger.warning('Twilio SMS failed for %s: %s', number, exc)

    return sent_any


def notify_coverage_event(event_type, gym_class, actor, slot_index, summary):
    """Send SMS text coverage alerts via Twilio (production) or terminal (local dev)."""
    if not getattr(settings, 'COVERAGE_SMS_ALERTS', True):
        return

    class_label = str(gym_class)
    if event_type == 'release':
        sms_body = f'O&B Scheduler - Coverage Needed: {summary}. Open Available Classes to claim.'
    else:
        sms_body = f'O&B Scheduler - Class Covered: {summary}. ({class_label})'

    recipients = list(
        CoachProfile.objects.filter(user__is_active=True)
        .filter(Q(user__is_superuser=True) | Q(role=CoachProfile.ROLE_OWNER) | Q(is_approved=True))
        .exclude(phone_number='')
        .values_list('phone_number', flat=True)
        .distinct()
    )
    if recipients:
        _send_twilio_sms(recipients, sms_body)
