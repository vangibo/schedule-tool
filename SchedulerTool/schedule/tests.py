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


class CoachVacationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_schedule')

    def test_coach_submit_edit_delete_vacation_and_permissions(self):
        from datetime import timedelta
        from django.utils import timezone
        from gyms.models import CoachVacation, GymMembership

        vanessa = User.objects.get(username='vanessa')
        vantest = User.objects.get(username='vantest')
        today = timezone.localdate()
        start_d = today + timedelta(days=5)
        end_d = today + timedelta(days=8)

        self.client.force_login(vanessa)
        resp_get = self.client.get(reverse('schedule:time_off'))
        self.assertEqual(resp_get.status_code, 200)
        self.assertContains(resp_get, 'Vacation &amp; Time Off')

        # Submit new vacation
        resp_create = self.client.post(
            reverse('schedule:time_off'),
            {
                'action': 'create',
                'start_date': start_d.isoformat(),
                'end_date': end_d.isoformat(),
                'note': 'Family trip',
            },
        )
        self.assertEqual(resp_create.status_code, 302)
        vac = CoachVacation.objects.get(coach=vanessa)
        self.assertEqual(vac.start_date, start_d)
        self.assertEqual(vac.end_date, end_d)
        self.assertEqual(vac.note, 'Family trip')

        # Edit vacation
        new_end = today + timedelta(days=10)
        resp_edit = self.client.post(
            reverse('schedule:time_off'),
            {
                'action': 'edit',
                'vacation_id': vac.id,
                'start_date': start_d.isoformat(),
                'end_date': new_end.isoformat(),
                'note': 'Extended trip',
            },
        )
        self.assertEqual(resp_edit.status_code, 302)
        vac.refresh_from_db()
        self.assertEqual(vac.end_date, new_end)
        self.assertEqual(vac.note, 'Extended trip')

        # Another coach cannot edit or delete vanessa's vacation
        self.client.force_login(vantest)
        resp_other_del = self.client.post(
            reverse('schedule:time_off'),
            {'action': 'delete', 'vacation_id': vac.id},
        )
        self.assertEqual(resp_other_del.status_code, 404)
        self.assertTrue(CoachVacation.objects.filter(pk=vac.id).exists())

        # Non-admin coach cannot access owner Coach Availability dashboard
        self.assertEqual(self.client.get(reverse('gyms:admin_availability')).status_code, 403)

        # Vanessa can delete her future vacation
        self.client.force_login(vanessa)
        resp_del = self.client.post(
            reverse('schedule:time_off'),
            {'action': 'delete', 'vacation_id': vac.id},
        )
        self.assertEqual(resp_del.status_code, 302)
        self.assertFalse(CoachVacation.objects.filter(pk=vac.id).exists())

    def test_vacation_boundaries_and_scheduling_enforcement(self):
        from datetime import timedelta
        from gyms.models import CoachVacation, Gym
        from gyms.tenancy import PILOT_GYM_SLUG

        gym = Gym.objects.get(slug=PILOT_GYM_SLUG)
        owner = User.objects.get(username='owner')
        vanessa = User.objects.get(username='vanessa')
        vantest = User.objects.get(username='vantest')

        # Pick 3 consecutive dates from existing classes
        classes = list(GymClass.objects.filter(gym=gym).order_by('date', 'row_order'))
        distinct_dates = sorted({c.date for c in classes})
        self.assertGreaterEqual(len(distinct_dates), 5)

        d_before = distinct_dates[1]
        d_start = distinct_dates[2]
        d_end = distinct_dates[3]
        d_after = distinct_dates[4]

        CoachVacation.objects.create(
            gym=gym,
            coach=vantest,
            start_date=d_start,
            end_date=d_end,
            note='Holiday',
        )

        # Ensure open slots on d_before, d_start, d_end, d_after
        c_before = GymClass.objects.filter(gym=gym, date=d_before).first()
        c_start = GymClass.objects.filter(gym=gym, date=d_start).first()
        c_end = GymClass.objects.filter(gym=gym, date=d_end).first()
        c_after = GymClass.objects.filter(gym=gym, date=d_after).first()

        for c in (c_before, c_start, c_end, c_after):
            c.coach_1 = vanessa
            c.coach_2 = None
            c.coach_2_open_to_release = False
            c.released_by_2 = None
            c.save(update_fields=['coach_1', 'coach_2', 'coach_2_open_to_release', 'released_by_2'])

        # 1) Claiming on start_date and end_date (inclusive) MUST fail
        ok_start, msg_start = claim_position(vantest, c_start.id, 1)
        self.assertFalse(ok_start)
        self.assertIn('scheduled vacation', msg_start)

        ok_end, msg_end = claim_position(vantest, c_end.id, 1)
        self.assertFalse(ok_end)
        self.assertIn('scheduled vacation', msg_end)

        # 2) Claiming BEFORE start_date and AFTER end_date MUST succeed
        ok_before, _ = claim_position(vantest, c_before.id, 1)
        self.assertTrue(ok_before)
        ok_after, _ = claim_position(vantest, c_after.id, 1)
        self.assertTrue(ok_after)

        # 3) Owner inline assignment, bulk assignment, and Assign Coaches view MUST reject vantest on d_start
        self.client.force_login(owner)
        inline_resp = self.client.post(
            reverse('schedule:admin_assign_coach', args=[c_start.id, 1]),
            {'coach_id': vantest.id},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(inline_resp.status_code, 400)
        self.assertFalse(inline_resp.json()['ok'])
        self.assertIn('vacation', inline_resp.json()['error'].lower())
        c_start.refresh_from_db()
        self.assertIsNone(c_start.coach_2)

        bulk_resp = self.client.post(
            reverse('schedule:admin_bulk_assign'),
            {
                f'coach_1_{c_start.id}': vanessa.id,
                f'coach_2_{c_start.id}': vantest.id,
            },
        )
        self.assertEqual(bulk_resp.status_code, 302)
        c_start.refresh_from_db()
        self.assertIsNone(c_start.coach_2)

        classes_resp = self.client.post(
            reverse('gyms:admin_classes'),
            {
                'class_id': c_start.id,
                'coach_1': vanessa.id,
                'coach_2': vantest.id,
            },
        )
        self.assertEqual(classes_resp.status_code, 302)
        c_start.refresh_from_db()
        self.assertIsNone(c_start.coach_2)

        # 4) Owner Coach Availability dashboard renders the vacation & filters by coach
        avail_resp = self.client.get(
            f"{reverse('gyms:admin_availability')}?month={d_start:%Y-%m}&coach={vantest.id}"
        )
        self.assertEqual(avail_resp.status_code, 200)
        self.assertContains(avail_resp, 'Holiday')

    def test_vacation_multi_gym_isolation(self):
        from datetime import timedelta
        from django.utils import timezone
        from gyms.models import CoachVacation, Gym, GymMembership

        gym_a = Gym.objects.create(name='Gym Alpha', slug='gym-alpha', status=Gym.STATUS_ACTIVE)
        gym_b = Gym.objects.create(name='Gym Beta', slug='gym-beta', status=Gym.STATUS_ACTIVE)

        coach = User.objects.create_user(username='multigymcoach', password='pw', first_name='Multi')
        owner_b = User.objects.create_user(username='ownerb', password='pw', first_name='OwnerB')

        GymMembership.objects.create(gym=gym_a, user=coach, role=GymMembership.ROLE_COACH, status=GymMembership.STATUS_ACTIVE)
        GymMembership.objects.create(gym=gym_b, user=coach, role=GymMembership.ROLE_COACH, status=GymMembership.STATUS_ACTIVE)
        GymMembership.objects.create(gym=gym_b, user=owner_b, role=GymMembership.ROLE_ADMIN, status=GymMembership.STATUS_ACTIVE)

        today = timezone.localdate()
        CoachVacation.objects.create(
            gym=gym_a,
            coach=coach,
            start_date=today,
            end_date=today + timedelta(days=2),
            note='Gym A only trip',
        )

        # In Gym B, coach is NOT on vacation and can claim a class on today
        cls_b = GymClass.objects.create(
            gym=gym_b,
            week_start=today,
            date=today,
            day_of_week=today.weekday(),
            row_order=1,
            time_label='5:30 AM',
            coach_1=None,
        )
        ok_b, msg_b = claim_position(coach, cls_b.id, 0, gym=gym_b)
        self.assertTrue(ok_b, msg_b)

        # Owner of Gym B cannot see Gym A's vacation on Coach Availability
        self.client.force_login(owner_b)
        resp_b = self.client.get(reverse('gyms:admin_availability'))
        self.assertEqual(resp_b.status_code, 200)
        self.assertNotContains(resp_b, 'Gym A only trip')

    def test_owner_home_landing_and_coach_isolation(self):
        owner = User.objects.get(username='owner')
        vanessa = User.objects.get(username='vanessa')

        # Owner lands on Home by default at '/' and '/home/'
        self.client.force_login(owner)
        resp_root = self.client.get(reverse('schedule:my_schedule'))
        self.assertEqual(resp_root.status_code, 200)
        self.assertContains(resp_root, 'Quick Actions')
        self.assertContains(resp_root, 'Add a Class')
        self.assertContains(resp_root, "Create Next Week&apos;s Schedule")
        self.assertContains(resp_root, 'Add a Coach')
        self.assertContains(resp_root, 'View entire schedule')
        self.assertContains(resp_root, 'View All')

        resp_home = self.client.get(reverse('schedule:owner_home'))
        self.assertEqual(resp_home.status_code, 200)

        # Owner can still view full My Classes at /my-classes/
        resp_my = self.client.get(reverse('schedule:my_classes'))
        self.assertEqual(resp_my.status_code, 200)
        self.assertContains(resp_my, 'My Classes')

        # Coach visiting '/' still sees My Classes (not Owner Home) and /home/ redirects
        self.client.force_login(vanessa)
        resp_coach = self.client.get(reverse('schedule:my_schedule'))
        self.assertEqual(resp_coach.status_code, 200)
        self.assertNotContains(resp_coach, 'Quick Actions')
        self.assertRedirects(self.client.get(reverse('schedule:owner_home')), reverse('schedule:my_schedule'))


class SingleCoachClassTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_schedule')

    def test_owner_can_mark_class_one_coach_done_and_block_second_claim(self):
        owner = User.objects.get(username='owner')
        vanessa = User.objects.get(username='vanessa')
        vantest = User.objects.get(username='vantest')

        cls = GymClass.objects.first()
        cls.coach_1 = vanessa
        cls.coach_2 = None
        cls.coach_1_open_to_release = False
        cls.coach_2_open_to_release = False
        cls.required_coaches = 2
        cls.save()

        self.assertTrue(cls.needs_coach)
        self.assertFalse(cls.is_fully_staffed)
        self.assertEqual(cls.open_positions_count, 1)
        self.assertEqual(cls.available_positions_count, 1)

        # Owner marks the class as 1-coach (Done)
        self.client.force_login(owner)
        resp = self.client.post(
            reverse('schedule:admin_toggle_required_coaches', args=[cls.id]),
            {'required_coaches': '1'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data['ok'])
        self.assertEqual(data['required_coaches'], 1)
        self.assertFalse(data['needs_coach'])

        cls.refresh_from_db()
        self.assertEqual(cls.required_coaches, 1)
        self.assertFalse(cls.needs_coach)
        self.assertTrue(cls.is_fully_staffed)
        self.assertEqual(cls.open_positions_count, 0)
        self.assertEqual(cls.available_positions_count, 0)
        self.assertEqual(cls.status, 'green')

        # Another coach cannot claim the empty 2nd slot
        ok, msg = claim_position(vantest, cls.id, 1, gym=cls.gym)
        self.assertFalse(ok)
        self.assertIn('only requires 1 coach', msg)

        # Owner can restore 2 required coaches
        resp_restore = self.client.post(
            reverse('schedule:admin_toggle_required_coaches', args=[cls.id]),
            {'required_coaches': '2'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(resp_restore.status_code, 200)
        cls.refresh_from_db()
        self.assertEqual(cls.required_coaches, 2)
        self.assertTrue(cls.needs_coach)

    def test_create_next_week_schedule_from_current_and_standard(self):
        from .services import sync_rolling_window

        owner = User.objects.get(username='owner')
        vanessa = User.objects.get(username='vanessa')
        weeks = sync_rolling_window()
        current_week = weeks[0]
        next_week = weeks[1]

        # Modify a class in current week so we can verify copying it
        cur_cls = GymClass.objects.filter(week_start=current_week['week_start']).order_by('date', 'row_order').first()
        cur_cls.coach_1 = vanessa
        cur_cls.coach_2 = owner
        cur_cls.save()

        self.client.force_login(owner)
        resp_copy = self.client.post(
            reverse('schedule:create_next_week_schedule'),
            {'source': 'current'},
        )
        self.assertEqual(resp_copy.status_code, 302)
        copied = GymClass.objects.filter(
            week_start=next_week['week_start'],
            day_of_week=cur_cls.day_of_week,
            time_label=cur_cls.time_label,
        ).first()
        self.assertIsNotNone(copied)
        self.assertEqual(copied.coach_1, vanessa)
        self.assertEqual(copied.coach_2, owner)

        # Now rebuild from standard templates
        resp_std = self.client.post(
            reverse('schedule:create_next_week_schedule'),
            {'source': 'standard'},
        )
        self.assertEqual(resp_std.status_code, 302)
        self.assertTrue(GymClass.objects.filter(week_start=next_week['week_start']).exists())

        # Future week on Weekly Schedule shows design guide banner instead of attention banner
        this_week_resp = self.client.get(reverse('schedule:full_schedule') + f"?week={current_week['week_key']}")
        self.assertContains(this_week_resp, 'id="attention-banner"')
        self.assertNotContains(this_week_resp, 'Reset to standard schedule')

        future_week = weeks[2]
        future_resp = self.client.get(reverse('schedule:full_schedule') + f"?week={future_week['week_key']}")
        self.assertContains(future_resp, 'Design your schedule')
        self.assertContains(future_resp, 'Reset to standard schedule')
        self.assertNotContains(future_resp, 'id="attention-banner"')


class SpotterAIAssistantTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_schedule')

    def test_ai_assistant_permissions_detection_recommendations_and_approval(self):
        from datetime import timedelta
        from django.test import override_settings
        from gyms.models import CoachVacation, Gym, GymMembership
        from .ai_assistant import analyze_week_schedule, enrich_with_llm
        from .services import sync_rolling_window

        owner = User.objects.get(username='owner')
        vanessa = User.objects.get(username='vanessa')
        vantest = User.objects.get(username='vantest')
        gym = Gym.objects.get(slug='f45-oak-and-broadway')
        weeks = sync_rolling_window(gym=gym)
        week = weeks[0]

        # Feature flag hides AI Assistant button by default and shows it when enabled
        self.client.force_login(owner)
        with override_settings(ENABLE_SPOTTER_AI=False):
            self.assertNotContains(self.client.get(reverse('schedule:owner_home')), 'Spotter AI Assistant')
            self.assertNotContains(self.client.get(reverse('schedule:full_schedule')), 'Spotter AI Assistant')
        with override_settings(ENABLE_SPOTTER_AI=True):
            self.assertContains(self.client.get(reverse('schedule:owner_home')), 'Spotter AI Assistant')
            self.assertContains(self.client.get(reverse('schedule:full_schedule')), 'Spotter AI Assistant')

        # Regular coach cannot access AI Assistant
        self.client.force_login(vanessa)
        self.assertEqual(self.client.get(reverse('schedule:ai_assistant')).status_code, 403)
        self.assertEqual(self.client.get(reverse('schedule:ai_analyze')).status_code, 403)

        # Prepare clean baseline with 4 non-overlapping classes (one per day Mon-Thu)
        all_week_classes = list(GymClass.objects.filter(gym=gym, week_start=week['week_start']).order_by('date', 'row_order'))
        seen_days = set()
        week_classes = []
        for c in all_week_classes:
            if c.day_of_week not in seen_days and len(week_classes) < 4:
                seen_days.add(c.day_of_week)
                c.coach_1 = vanessa
                c.coach_2 = vantest
                c.coach_1_open_to_release = False
                c.coach_2_open_to_release = False
                c.released_by_1 = None
                c.released_by_2 = None
                c.required_coaches = 2
                c.save()
                week_classes.append(c)
            else:
                c.delete()

        # 1. Class with 2 coaches and no conflicts -> 0 issues for that class
        clean_analysis = analyze_week_schedule(gym, week)
        self.assertEqual(clean_analysis['overall_status'], 'green')
        self.assertEqual(clean_analysis['stats']['issues_count'], 0)

        # 2. Class with only 1 assigned coach (missing Coach 2)
        c_missing = week_classes[0]
        c_missing.coach_2 = None
        c_missing.save()

        # 3. Coach scheduled during registered vacation
        c_vac = week_classes[1]
        CoachVacation.objects.create(
            gym=gym,
            coach=vanessa,
            start_date=c_vac.date,
            end_date=c_vac.date,
            note='Vacation test',
        )

        # 4. Overlapping classes for vantest on another day
        c_overlap_a = week_classes[2]
        c_overlap_b = GymClass.objects.create(
            gym=gym,
            week_start=week['week_start'],
            date=c_overlap_a.date,
            day_of_week=c_overlap_a.day_of_week,
            row_order=c_overlap_a.row_order,
            time_label=c_overlap_a.time_label,
            class_name='Extra Session',
            coach_1=vantest,
            coach_2=owner,
        )

        # 5. Class with released assignment (open_to_release)
        c_rel = week_classes[3]
        c_rel.coach_1_open_to_release = True
        c_rel.save()

        analysis = analyze_week_schedule(gym, week)
        issue_types = {i['issue_type'] for i in analysis['issues']}
        self.assertIn('incomplete_staffing', issue_types)
        self.assertIn('vacation_conflict', issue_types)
        self.assertIn('overlapping_assignment', issue_types)
        self.assertIn('unclaimed_release', issue_types)

        # 10. AI service unavailable fallback still preserves deterministic analysis
        with override_settings(OPENAI_API_KEY=''):
            enriched = enrich_with_llm(analysis, gym.name)
        self.assertEqual(enriched['ai_status'], 'unavailable')
        self.assertGreater(len(enriched['issues']), 0)

        # 7. Owner approves a recommended coach for c_missing
        missing_issue = next(i for i in enriched['issues'] if i['class_id'] == c_missing.id and i['issue_type'] == 'incomplete_staffing')
        self.assertGreater(len(missing_issue['recommendations']), 0)
        rec_coach_id = missing_issue['recommendations'][0]['coach_id']

        self.client.force_login(owner)
        apply_resp = self.client.post(
            reverse('schedule:ai_apply'),
            {'class_id': c_missing.id, 'slot_index': 1, 'coach_id': rec_coach_id},
        )
        self.assertEqual(apply_resp.status_code, 200)
        self.assertTrue(apply_resp.json()['ok'])
        c_missing.refresh_from_db()
        self.assertEqual(c_missing.coach_2_id, rec_coach_id)

        # 8. Coach becomes unavailable between recommendation and approval -> revalidation blocks save
        c_missing.coach_2 = None
        c_missing.save()
        rec_user = User.objects.get(pk=rec_coach_id)
        CoachVacation.objects.create(
            gym=gym,
            coach=rec_user,
            start_date=c_missing.date,
            end_date=c_missing.date,
        )
        blocked_resp = self.client.post(
            reverse('schedule:ai_apply'),
            {'class_id': c_missing.id, 'slot_index': 1, 'coach_id': rec_coach_id},
        )
        self.assertEqual(blocked_resp.status_code, 400)
        self.assertFalse(blocked_resp.json()['ok'])
        c_missing.refresh_from_db()
        self.assertIsNone(c_missing.coach_2_id)

        # 6. No eligible replacement coaches when all active coaches are on vacation on that date
        for m in GymMembership.objects.filter(gym=gym, status=GymMembership.STATUS_ACTIVE):
            CoachVacation.objects.get_or_create(
                gym=gym,
                coach=m.user,
                start_date=c_missing.date,
                end_date=c_missing.date,
            )
        no_coach_analysis = analyze_week_schedule(gym, week)
        no_coach_issue = next(i for i in no_coach_analysis['issues'] if i['class_id'] == c_missing.id and i['issue_type'] == 'incomplete_staffing')
        self.assertEqual(no_coach_issue['recommendations'], [])
        self.assertIn('No eligible coaches', no_coach_issue['recommended_action'])

        # 9. Cross-tenant isolation: another gym's owner cannot apply changes to this gym's class
        other_gym = Gym.objects.create(name='Other Gym', slug='other-gym', status=Gym.STATUS_ACTIVE)
        other_owner = User.objects.create_user(username='other_owner', password='pw')
        GymMembership.objects.create(gym=other_gym, user=other_owner, role=GymMembership.ROLE_ADMIN, status=GymMembership.STATUS_ACTIVE)
        self.client.force_login(other_owner)
        cross_resp = self.client.post(
            reverse('gym_workspace:ai_apply', args=[other_gym.slug]),
            {'class_id': c_missing.id, 'slot_index': 1, 'coach_id': owner.id},
        )
        self.assertEqual(cross_resp.status_code, 400)
        self.assertFalse(cross_resp.json()['ok'])
        c_overlap_b.delete()


class OwnerHomeAddClassPanelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_schedule')

    def test_in_page_add_class_permissions_conflict_check_and_save(self):
        from datetime import date, timedelta
        from gyms.models import CoachVacation, Gym

        owner = User.objects.get(username='owner')
        vanessa = User.objects.get(username='vanessa')
        gym = Gym.objects.get(slug='f45-oak-and-broadway')

        # Regular coach gets 403 Forbidden
        self.client.force_login(vanessa)
        self.assertEqual(self.client.get(reverse('schedule:owner_add_class_check')).status_code, 403)
        self.assertEqual(self.client.post(reverse('schedule:owner_add_class')).status_code, 403)

        # Owner sees Add a Class side panel on Home
        self.client.force_login(owner)
        home_resp = self.client.get(reverse('schedule:owner_home'))
        self.assertEqual(home_resp.status_code, 200)
        self.assertContains(home_resp, 'id="add-class-panel"')
        self.assertContains(home_resp, 'id="btn-open-add-class"')

        # Pick a future date with no classes yet (30 days out)
        target_d = date.today() + timedelta(days=30)
        CoachVacation.objects.create(
            gym=gym,
            coach=vanessa,
            start_date=target_d,
            end_date=target_d,
        )

        # Live check shows vanessa on vacation and no class conflicts at 08:00
        check_resp = self.client.get(
            reverse('schedule:owner_add_class_check'),
            {'date': target_d.isoformat(), 'start_time': '08:00', 'duration': '45'},
        )
        self.assertEqual(check_resp.status_code, 200)
        data = check_resp.json()
        self.assertTrue(data['ok_to_save'])
        van_entry = next(c for c in data['coaches'] if c['id'] == vanessa.id)
        self.assertFalse(van_entry['available'])
        self.assertIn('vacation', van_entry['status_label'].lower())

        # Saving with vanessa (on vacation) is blocked server-side
        bad_save = self.client.post(
            reverse('schedule:owner_add_class'),
            {
                'date': target_d.isoformat(),
                'start_time': '08:00',
                'duration': '45',
                'coach_1': vanessa.id,
            },
        )
        self.assertEqual(bad_save.status_code, 400)
        self.assertFalse(bad_save.json()['ok'])

        # Saving without any coaches succeeds
        good_save = self.client.post(
            reverse('schedule:owner_add_class'),
            {
                'date': target_d.isoformat(),
                'start_time': '08:00',
                'duration': '60',
                'class_name': 'Bootcamp',
                'required_coaches': '2',
            },
        )
        self.assertEqual(good_save.status_code, 200)
        self.assertTrue(good_save.json()['ok'])
        created = GymClass.objects.get(pk=good_save.json()['class_id'])
        self.assertEqual(created.time_label, '8:00 AM')
        self.assertEqual(created.duration_minutes, 60)
        self.assertEqual(created.class_name, 'Bootcamp')

        # Overlapping class at 08:30 on the same date is blocked
        overlap_save = self.client.post(
            reverse('schedule:owner_add_class'),
            {
                'date': target_d.isoformat(),
                'start_time': '08:30',
                'duration': '45',
            },
        )
        self.assertEqual(overlap_save.status_code, 400)
        self.assertFalse(overlap_save.json()['ok'])

        # Home page renders Monday-Sunday dropdown and recurring schedule checkbox
        self.assertContains(home_resp, '<select id="add-class-date"')
        self.assertContains(home_resp, 'id="add-class-recurring"')

        # Saving with scope='all_future' creates a ClassTemplate and classes across future weeks
        from .services import sync_rolling_window
        weeks = sync_rolling_window(gym=gym)
        first_monday = weeks[0]['week_start']
        recurring_save = self.client.post(
            reverse('schedule:owner_add_class'),
            {
                'date': first_monday.isoformat(),
                'start_time': '13:30',
                'duration': '45',
                'scope': 'all_future',
            },
        )
        self.assertEqual(recurring_save.status_code, 200)
        rec_data = recurring_save.json()
        self.assertTrue(rec_data['ok'])
        self.assertGreaterEqual(rec_data['created_count'], len(weeks))
        self.assertEqual(
            GymClass.objects.filter(gym=gym, time_label='1:30 PM', day_of_week=0).count(),
            len(weeks),
        )
