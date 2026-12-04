from unittest.mock import MagicMock, patch
import urllib.parse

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

    def test_coverage_email_alerts_fire_only_on_release(self):
        vanessa = User.objects.get(username='vanessa')
        vanessa.email = 'vanessa@example.com'
        vanessa.save(update_fields=['email'])
        vantest = User.objects.get(username='vantest')
        vantest.email = 'vantest@example.com'
        vantest.save(update_fields=['email'])

        cls = GymClass.objects.filter(coach_1=vanessa).first()

        with self.captureOnCommitCallbacks(execute=True):
            ok, _ = release_position(vanessa, cls.id, 0, schedule_url='https://example.com/schedule/')
            self.assertTrue(ok)

        self.assertEqual(len(mail.outbox), 1)

    @override_settings(
        COVERAGE_TEXT_ALERTS=True,
        TWILIO_ACCOUNT_SID='AC_TEST_123',
        TWILIO_AUTH_TOKEN='test_token',
        TWILIO_FROM_NUMBER='+16045550000',
        TWILIO_WHATSAPP_ENABLED=False,
    )
    def test_coverage_text_alerts_fire_only_on_release_excluding_actor(self):
        from gyms.models import GymMembership

        vanessa = User.objects.get(username='vanessa')
        vantest = User.objects.get(username='vantest')
        GymMembership.objects.filter(user=vanessa).update(phone_number='604-555-1111')
        GymMembership.objects.filter(user=vantest).update(phone_number='604-555-2222')

        cls = GymClass.objects.filter(coach_1=vanessa).first()
        mock_resp = MagicMock()
        mock_resp.status = 201
        mock_resp.__enter__.return_value = mock_resp

        with patch('schedule.notifications.urllib.request.urlopen', return_value=mock_resp) as mock_open:
            with self.captureOnCommitCallbacks(execute=True):
                ok, _ = release_position(vanessa, cls.id, 0, schedule_url='https://example.com/schedule/')
                self.assertTrue(ok)

            self.assertEqual(mock_open.call_count, 1)
            req = mock_open.call_args[0][0]
            payload = urllib.parse.parse_qs(req.data.decode('utf-8'))
            self.assertEqual(payload['From'][0], '+16045550000')
            self.assertEqual(payload['To'][0], '+16045552222')
            self.assertIn('released the shift on', payload['Body'][0])

            # Claiming should NOT send a text alert
            with self.captureOnCommitCallbacks(execute=True):
                ok_claim, _ = claim_position(vantest, cls.id, 0)
                self.assertTrue(ok_claim)
            self.assertEqual(mock_open.call_count, 1)

    @override_settings(
        COVERAGE_TEXT_ALERTS=True,
        TWILIO_ACCOUNT_SID='AC_TEST_123',
        TWILIO_AUTH_TOKEN='test_token',
        TWILIO_FROM_NUMBER='+14155238886',
        TWILIO_WHATSAPP_ENABLED=True,
    )
    def test_coverage_whatsapp_prefix_when_enabled(self):
        from gyms.models import GymMembership

        vanessa = User.objects.get(username='vanessa')
        vantest = User.objects.get(username='vantest')
        GymMembership.objects.filter(user=vantest).update(phone_number='+16045552222')

        cls = GymClass.objects.filter(coach_1=vanessa).first()
        mock_resp = MagicMock()
        mock_resp.status = 201
        mock_resp.__enter__.return_value = mock_resp

        with patch('schedule.notifications.urllib.request.urlopen', return_value=mock_resp) as mock_open:
            with self.captureOnCommitCallbacks(execute=True):
                ok, _ = release_position(vanessa, cls.id, 0)
                self.assertTrue(ok)

            self.assertEqual(mock_open.call_count, 1)
            req = mock_open.call_args[0][0]
            payload = urllib.parse.parse_qs(req.data.decode('utf-8'))
            self.assertEqual(payload['From'][0], 'whatsapp:+14155238886')
            self.assertEqual(payload['To'][0], 'whatsapp:+16045552222')
        self.assertIn('Coverage Needed', mail.outbox[0].subject)
        self.assertIn('released the shift on', mail.outbox[0].body)
        self.assertIn('https://example.com/schedule/', mail.outbox[0].body)

        # Claiming should NOT send a notification email
        with self.captureOnCommitCallbacks(execute=True):
            ok_claim, _ = claim_position(vantest, cls.id, 0)
            self.assertTrue(ok_claim)

        self.assertEqual(len(mail.outbox), 1)

    @override_settings(
        COVERAGE_TEXT_ALERTS=True,
        TWILIO_ACCOUNT_SID='AC_TEST_123',
        TWILIO_AUTH_TOKEN='test_token',
        TWILIO_FROM_NUMBER='+16045550000',
        TWILIO_WHATSAPP_ENABLED=False,
    )
    def test_coverage_text_alerts_fire_only_on_release_excluding_actor(self):
        from gyms.models import GymMembership

        vanessa = User.objects.get(username='vanessa')
        vantest = User.objects.get(username='vantest')
        GymMembership.objects.filter(user=vanessa).update(phone_number='604-555-1111')
        GymMembership.objects.filter(user=vantest).update(phone_number='604-555-2222')

        cls = GymClass.objects.filter(coach_1=vanessa).first()
        mock_resp = MagicMock()
        mock_resp.status = 201
        mock_resp.__enter__.return_value = mock_resp

        with patch('schedule.notifications.urllib.request.urlopen', return_value=mock_resp) as mock_open:
            with self.captureOnCommitCallbacks(execute=True):
                ok, _ = release_position(vanessa, cls.id, 0, schedule_url='https://example.com/schedule/')
                self.assertTrue(ok)

            self.assertEqual(mock_open.call_count, 1)
            req = mock_open.call_args[0][0]
            payload = urllib.parse.parse_qs(req.data.decode('utf-8'))
            self.assertEqual(payload['From'][0], '+16045550000')
            self.assertEqual(payload['To'][0], '+16045552222')
            self.assertIn('released the shift on', payload['Body'][0])

            # Claiming should NOT send a text alert
            with self.captureOnCommitCallbacks(execute=True):
                ok_claim, _ = claim_position(vantest, cls.id, 0)
                self.assertTrue(ok_claim)
            self.assertEqual(mock_open.call_count, 1)

    @override_settings(
        COVERAGE_TEXT_ALERTS=True,
        TWILIO_ACCOUNT_SID='AC_TEST_123',
        TWILIO_AUTH_TOKEN='test_token',
        TWILIO_FROM_NUMBER='+14155238886',
        TWILIO_WHATSAPP_ENABLED=True,
    )
    def test_coverage_whatsapp_prefix_when_enabled(self):
        from gyms.models import GymMembership

        vanessa = User.objects.get(username='vanessa')
        vantest = User.objects.get(username='vantest')
        GymMembership.objects.filter(user=vantest).update(phone_number='+16045552222')

        cls = GymClass.objects.filter(coach_1=vanessa).first()
        mock_resp = MagicMock()
        mock_resp.status = 201
        mock_resp.__enter__.return_value = mock_resp

        with patch('schedule.notifications.urllib.request.urlopen', return_value=mock_resp) as mock_open:
            with self.captureOnCommitCallbacks(execute=True):
                ok, _ = release_position(vanessa, cls.id, 0)
                self.assertTrue(ok)

            self.assertEqual(mock_open.call_count, 1)
            req = mock_open.call_args[0][0]
            payload = urllib.parse.parse_qs(req.data.decode('utf-8'))
            self.assertEqual(payload['From'][0], 'whatsapp:+14155238886')
            self.assertEqual(payload['To'][0], 'whatsapp:+16045552222')

    def test_authenticated_views_and_admin_permissions(self):
        vanessa = User.objects.get(username='vanessa')
        owner = User.objects.get(username='owner')

        self.client.force_login(vanessa)
        self.assertEqual(self.client.get(reverse('schedule:my_schedule')).status_code, 200)
        self.assertEqual(self.client.get(reverse('schedule:available_classes')).status_code, 200)
        self.assertEqual(self.client.get(reverse('schedule:full_schedule')).status_code, 200)
        self.assertEqual(self.client.get(reverse('schedule:api_version')).status_code, 200)
        self.assertEqual(self.client.get(reverse('schedule:past_schedules')).status_code, 403)
        self.assertNotEqual(self.client.get('/admin/').status_code, 200)

        self.client.force_login(owner)
        self.assertEqual(self.client.get('/admin/').status_code, 200)
        self.assertEqual(self.client.get(reverse('schedule:full_schedule')).status_code, 200)
        self.assertEqual(self.client.get(reverse('schedule:past_schedules')).status_code, 200)

    def test_past_4_weeks_retained_and_older_weeks_pruned(self):
        from datetime import timedelta
        from gyms.models import Gym
        from gyms.tenancy import PILOT_GYM_SLUG
        from schedule.services import get_monday_of_current_week, sync_rolling_window

        pilot_gym = Gym.objects.get(slug=PILOT_GYM_SLUG)
        base_monday = get_monday_of_current_week()
        week_2_ago = base_monday - timedelta(days=14)
        week_5_ago = base_monday - timedelta(days=35)

        recent_past = GymClass.objects.create(
            gym=pilot_gym,
            date=week_2_ago,
            time_label='5:30 AM',
        )
        old_past = GymClass.objects.create(
            gym=pilot_gym,
            date=week_5_ago,
            time_label='5:30 AM',
        )

        sync_rolling_window(gym=pilot_gym)
        self.assertTrue(GymClass.objects.filter(pk=recent_past.pk).exists())
        self.assertFalse(GymClass.objects.filter(pk=old_past.pk).exists())

    def test_open_to_release_keeps_coach_until_claimed(self):
        from schedule.services import toggle_open_to_release

        vanessa = User.objects.get(username='vanessa')
        vantest = User.objects.get(username='vantest')
        cls = GymClass.objects.filter(coach_1=vanessa).first()
        self.assertIsNotNone(cls)

        # Vanessa cannot toggle a slot she isn't assigned to; vantest cannot toggle vanessa's slot
        ok_wrong, _ = toggle_open_to_release(vantest, cls.id, 0)
        self.assertFalse(ok_wrong)

        # Vanessa marks her slot as Open to release via HTTP view
        self.client.force_login(vanessa)
        resp = self.client.post(reverse('schedule:toggle_open_to_release', args=[cls.id, 0]))
        self.assertEqual(resp.status_code, 302)
        cls.refresh_from_db()
        self.assertEqual(cls.coach_1, vanessa)
        self.assertTrue(cls.coach_1_open_to_release)

        # Vantest sees the class under Available Classes and can claim it
        self.client.force_login(vantest)
        avail_resp = self.client.get(reverse('schedule:available_classes'), {'scope': 'all'})
        self.assertEqual(avail_resp.status_code, 200)
        self.assertContains(avail_resp, 'Open to release')

        claim_resp = self.client.post(reverse('schedule:claim_class', args=[cls.id, 0]))
        self.assertEqual(claim_resp.status_code, 302)
        cls.refresh_from_db()
        self.assertEqual(cls.coach_1, vantest)
        self.assertFalse(cls.coach_1_open_to_release)

    def test_unclaimed_release_auto_reassigns_6_hours_before_class(self):
        from datetime import timedelta
        from schedule.services import get_class_start_datetime, reclaim_unclaimed_releases

        vanessa = User.objects.get(username='vanessa')
        cls = GymClass.objects.filter(coach_1=vanessa).order_by('-date').first()
        self.assertIsNotNone(cls)

        ok, _ = release_position(vanessa, cls.id, 0)
        self.assertTrue(ok)
        cls.refresh_from_db()
        self.assertIsNone(cls.coach_1)
        self.assertEqual(cls.released_by_1, vanessa)

        class_start = get_class_start_datetime(cls)
        self.assertIsNotNone(class_start)

        # 7 hours before class -> still unclaimed / open
        reclaimed_early = reclaim_unclaimed_releases(gym=cls.gym, now=class_start - timedelta(hours=7))
        self.assertEqual(reclaimed_early, 0)
        cls.refresh_from_db()
        self.assertIsNone(cls.coach_1)

        # 5 hours 59 minutes before class (within 6-hour cutoff) -> auto-reassigned to vanessa
        reclaimed_now = reclaim_unclaimed_releases(gym=cls.gym, now=class_start - timedelta(hours=5, minutes=59))
        self.assertGreaterEqual(reclaimed_now, 1)
        cls.refresh_from_db()
        self.assertEqual(cls.coach_1, vanessa)
        self.assertIsNone(cls.released_by_1)
        self.assertTrue(
            ScheduleAuditLog.objects.filter(gym=cls.gym, action=ScheduleAuditLog.ACTION_AUTO_REASSIGN).exists()
        )

    def test_admin_inline_coach_assignment_on_current_schedule(self):
        owner = User.objects.get(username='owner')
        vanessa = User.objects.get(username='vanessa')
        vantest = User.objects.get(username='vantest')

        cls = GymClass.objects.filter(coach_2__isnull=True).first()
        self.assertIsNotNone(cls)

        # Regular coach is blocked from admin inline assignment
        self.client.force_login(vanessa)
        forbidden = self.client.post(
            reverse('schedule:admin_assign_coach', args=[cls.id, 1]),
            {'coach_id': vantest.id},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(forbidden.status_code, 403)

        # Gym admin sees dropdowns on Current Schedule (and no /admin/ links)
        self.client.force_login(owner)
        sched_resp = self.client.get(reverse('schedule:full_schedule'))
        self.assertEqual(sched_resp.status_code, 200)
        self.assertContains(sched_resp, 'admin-coach-select')
        self.assertNotContains(sched_resp, '/admin/schedule/gymclass/')

        # Gym admin assigns vantest inline via AJAX
        assign_resp = self.client.post(
            reverse('schedule:admin_assign_coach', args=[cls.id, 1]),
            {'coach_id': vantest.id},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(assign_resp.status_code, 200)
        self.assertTrue(assign_resp.json()['ok'])
        cls.refresh_from_db()
        self.assertEqual(cls.coach_2, vantest)

        # Gym admin can bulk-save multiple coach changes in one POST
        bulk_resp = self.client.post(
            reverse('schedule:admin_bulk_assign'),
            {
                f'coach_1_{cls.id}': vanessa.id,
                f'coach_2_{cls.id}': '',
            },
        )
        self.assertEqual(bulk_resp.status_code, 302)
        cls.refresh_from_db()
        self.assertEqual(cls.coach_1, vanessa)
        self.assertIsNone(cls.coach_2)
