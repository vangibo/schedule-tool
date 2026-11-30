from unittest.mock import MagicMock, patch

from django.contrib.auth.models import User
from django.core import mail
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from schedule.models import GymClass, ScheduleAuditLog
from schedule.services import claim_position, release_position


class ScheduleWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_schedule')

    def test_release_and_claim_workflow(self):
        eric = User.objects.get(username='eric')
        conor = User.objects.get(username='conor')
        cls = GymClass.objects.filter(coach_1=eric).first()
        self.assertIsNotNone(cls)
        co_coach_before = cls.coach_2

        ok, _ = release_position(eric, cls.id, 0)
        self.assertTrue(ok)
        cls.refresh_from_db()
        self.assertIsNone(cls.coach_1)
        self.assertEqual(cls.coach_2, co_coach_before)

        ok_claim, _ = claim_position(conor, cls.id, 0)
        self.assertTrue(ok_claim)
        cls.refresh_from_db()
        self.assertEqual(cls.coach_1, conor)

        ok_dup, _ = claim_position(eric, cls.id, 0)
        self.assertFalse(ok_dup)
        self.assertGreaterEqual(ScheduleAuditLog.objects.count(), 2)

    @override_settings(
        WHATSAPP_GROUP_WEBHOOK_URL='https://example.com/whatsapp-hook',
        WHATSAPP_GROUP_ID='120363000000000000@g.us',
    )
    @patch('schedule.notifications.urllib.request.urlopen')
    def test_coverage_email_and_whatsapp_alerts_fire_on_release_and_claim(self, mock_urlopen):
        mock_resp = MagicMock()
        mock_resp.status = 200
        mock_urlopen.return_value.__enter__.return_value = mock_resp

        eric = User.objects.get(username='eric')
        eric.email = 'eric@example.com'
        eric.save(update_fields=['email'])
        conor = User.objects.get(username='conor')
        conor.email = 'conor@example.com'
        conor.save(update_fields=['email'])

        cls = GymClass.objects.filter(coach_1=eric).first()

        with self.captureOnCommitCallbacks(execute=True):
            ok, _ = release_position(eric, cls.id, 0)
            self.assertTrue(ok)

        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Coverage Needed', mail.outbox[0].subject)
        self.assertEqual(mock_urlopen.call_count, 1)

        with self.captureOnCommitCallbacks(execute=True):
            ok_claim, _ = claim_position(conor, cls.id, 0)
            self.assertTrue(ok_claim)

        self.assertEqual(len(mail.outbox), 2)
        self.assertIn('Class Covered', mail.outbox[1].subject)
        self.assertEqual(mock_urlopen.call_count, 2)

    def test_authenticated_views_and_admin_permissions(self):
        eric = User.objects.get(username='eric')
        owner = User.objects.get(username='owner')

        self.client.force_login(eric)
        self.assertEqual(self.client.get(reverse('schedule:my_schedule')).status_code, 200)
        self.assertEqual(self.client.get(reverse('schedule:available_classes')).status_code, 200)
        self.assertEqual(self.client.get(reverse('schedule:full_schedule')).status_code, 200)
        self.assertEqual(self.client.get(reverse('schedule:api_version')).status_code, 200)
        self.assertNotEqual(self.client.get('/admin/').status_code, 200)

        self.client.force_login(owner)
        self.assertEqual(self.client.get('/admin/').status_code, 200)
        self.assertEqual(self.client.get(reverse('schedule:full_schedule')).status_code, 200)
