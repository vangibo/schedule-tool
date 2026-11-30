from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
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

        # Cannot claim own other slot if already in class; Conor can claim slot 0
        ok_claim, _ = claim_position(conor, cls.id, 0)
        self.assertTrue(ok_claim)
        cls.refresh_from_db()
        self.assertEqual(cls.coach_1, conor)

        # Second coach cannot claim an already taken slot
        ok_dup, _ = claim_position(eric, cls.id, 0)
        self.assertFalse(ok_dup)
        self.assertGreaterEqual(ScheduleAuditLog.objects.count(), 2)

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
