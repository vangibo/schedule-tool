import json
import logging
import urllib.error
import urllib.request

from django.conf import settings
from django.core.mail.backends.console import EmailBackend as ConsoleEmailBackend

logger = logging.getLogger(__name__)


class ResendOrConsoleEmailBackend(ConsoleEmailBackend):
    """Uses Resend REST API in production when RESEND_API_KEY is set, and prints to terminal locally."""

    def send_messages(self, email_messages):
        resend_key = getattr(settings, 'RESEND_API_KEY', '')
        if settings.DEBUG or not resend_key:
            return super().send_messages(email_messages)

        sent_count = 0
        for message in email_messages:
            if not message.to:
                continue
            payload = {
                'from': message.from_email or getattr(settings, 'DEFAULT_FROM_EMAIL', 'O&B Scheduler <onboarding@resend.dev>'),
                'to': list(message.to),
                'subject': message.subject,
                'text': message.body,
            }
            html_alternatives = [
                content for content, mimetype in getattr(message, 'alternatives', [])
                if mimetype == 'text/html'
            ]
            if html_alternatives:
                payload['html'] = html_alternatives[0]

            req = urllib.request.Request(
                'https://api.resend.com/emails',
                data=json.dumps(payload).encode('utf-8'),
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
                        sent_count += 1
            except urllib.error.URLError as exc:
                logger.warning('Resend email failed: %s', exc)
                if not self.fail_silently:
                    raise
        return sent_count
