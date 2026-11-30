from unittest.mock import MagicMock, patch

from django.contrib.auth.models import User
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
        vanessa = User.objects.get(username='vanessa')
        vantest = User.objects.get(username='vantest')
        cls = GymClass.objects.filter(coach_1=vanessa).first()
        self.assertIsNotNone(cls)
        co_coach_before = cls.coach_2

        ok, _ = release_position(vanessa, cls.id, 0)
        self.assertTrue(ok)
        cls.refresh_from_db()
        self.assertIsNone(cls.coach_1)
        self.assertEqual(cls.coach_2, co_coach_before)

        ok_claim, _ = claim_position(vantest, cls.id, 0)
        self.assertTrue(ok_claim)
        cls.refresh_from_db()
        self.assertEqual(cls.coach_1, vantest)

        ok_dup, _ = claim_position(vanessa, cls.id, 0)
        self.assertFalse(ok_dup)
        self.assertGreaterEqual(ScheduleAuditLog.objects.count(), 2)

    @override_settings(
        DEBUG=False,
        TWILIO_ACCOUNT_SID='ACtest123',
        TWILIO_AUTH_TOKEN='secret123',
        TWILIO_FROM_NUMBER='+16045550100',
    )
    @patch('schedule.notifications.urllib.request.urlopen')
    def test_coverage_sms_alerts_fire_on_release_and_claim(self, mock_urlopen):
        mock_resp = MagicMock()
        mock_resp.status = 201
        mock_urlopen.return_value.__enter__.return_value = mock_resp

        vanessa = User.objects.get(username='vanessa')
        vanessa.profile.phone_number = '+16045550101'
        vanessa.profile.save(update_fields=['phone_number'])

        vantest = User.objects.get(username='vantest')
        vantest.profile.phone_number = '+16045550102'
        vantest.profile.save(update_fields=['phone_number'])

        cls = GymClass.objects.filter(coach_1=vanessa).first()

        with self.captureOnCommitCallbacks(execute=True):
            ok, _ = release_position(vanessa, cls.id, 0)
            self.assertTrue(ok)

        self.assertEqual(mock_urlopen.call_count, 2)

        with self.captureOnCommitCallbacks(execute=True):
            ok_claim, _ = claim_position(vantest, cls.id, 0)
            self.assertTrue(ok_claim)

        self.assertEqual(mock_urlopen.call_count, 4)

    def test_authenticated_views_and_admin_permissions(self):
        vanessa = User.objects.get(username='vanessa')
        owner = User.objects.get(username='owner')

        self.client.force_login(vanessa)
        self.assertEqual(self.client.get(reverse('schedule:my_schedule')).status_code, 200)
        self.assertEqual(self.client.get(reverse('schedule:available_classes')).status_code, 200)
        self.assertEqual(self.client.get(reverse('schedule:full_schedule')).status_code, 200)
        self.assertEqual(self.client.get(reverse('schedule:api_version')).status_code, 200)
        self.assertNotEqual(self.client.get('/admin/').status_code, 200)

        self.client.force_login(owner)
        self.assertEqual(self.client.get('/admin/').status_code, 200)
        self.assertEqual(self.client.get(reverse('schedule:full_schedule')).status_code, 200)
