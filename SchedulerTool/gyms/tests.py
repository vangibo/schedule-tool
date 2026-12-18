from datetime import timedelta

from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from gyms.models import (
    Gym,
    GymBranding,
    GymConfiguration,
    GymMembership,
    GymSubscription,
)
from gyms.tenancy import PILOT_GYM_SLUG, SESSION_ACTIVE_GYM_KEY
from schedule.models import ClassTemplate, GymClass
from schedule.services import claim_position, release_position, sync_rolling_window


class MultiTenantIsolationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.gym_a = Gym.objects.create(slug='kitsilano-fitness', name='Kitsilano Fitness', status=Gym.STATUS_ACTIVE)
        GymBranding.objects.create(gym=cls.gym_a, app_title='Kitsilano App', primary_color='#14532d', accent_color='#16a34a')
        GymConfiguration.objects.create(gym=cls.gym_a)
        GymSubscription.objects.create(gym=cls.gym_a, plan=GymSubscription.PLAN_GROWTH, status=GymSubscription.STATUS_ACTIVE)

        cls.gym_b = Gym.objects.create(slug='westside-athletics', name='Westside Athletics', status=Gym.STATUS_ACTIVE)
        GymBranding.objects.create(gym=cls.gym_b, app_title='Westside App', primary_color='#1e3a8a', accent_color='#2563eb')
        GymConfiguration.objects.create(gym=cls.gym_b)
        GymSubscription.objects.create(gym=cls.gym_b, plan=GymSubscription.PLAN_STARTER, status=GymSubscription.STATUS_ACTIVE)

        cls.coach_a = User.objects.create_user(username='coach_a', password='pass1234', email='coacha@example.com', first_name='Alice')
        cls.coach_b = User.objects.create_user(username='coach_b', password='pass1234', email='coachb@example.com', first_name='Bob')
        cls.multi_user = User.objects.create_user(username='multi_user', password='pass1234', email='multi@example.com', first_name='Sam')

        GymMembership.objects.create(gym=cls.gym_a, user=cls.coach_a, role=GymMembership.ROLE_COACH, status=GymMembership.STATUS_ACTIVE)
        GymMembership.objects.create(gym=cls.gym_b, user=cls.coach_b, role=GymMembership.ROLE_COACH, status=GymMembership.STATUS_ACTIVE)

        # Same user is a coach in Gym A and an admin in Gym B
        GymMembership.objects.create(gym=cls.gym_a, user=cls.multi_user, role=GymMembership.ROLE_COACH, status=GymMembership.STATUS_ACTIVE)
        GymMembership.objects.create(gym=cls.gym_b, user=cls.multi_user, role=GymMembership.ROLE_ADMIN, status=GymMembership.STATUS_ACTIVE)

    def test_pilot_gym_migration_seeded(self):
        pilot = Gym.objects.get(slug=PILOT_GYM_SLUG)
        self.assertEqual(pilot.name, 'F45 Oak & Broadway')
        self.assertEqual(pilot.status, Gym.STATUS_ACTIVE)
        self.assertEqual(pilot.branding.app_title, 'O&B Scheduler')

    def test_duplicate_template_slug_allowed_across_gyms_not_within_same_gym(self):
        tpl_a = ClassTemplate.objects.create(
            gym=self.gym_a,
            slug='mon-530am',
            day_of_week=0,
            row_order=1,
            time_label='5:30 AM',
            default_coach_1=self.coach_a,
        )
        tpl_b = ClassTemplate.objects.create(
            gym=self.gym_b,
            slug='mon-530am',
            day_of_week=0,
            row_order=1,
            time_label='5:30 AM',
            default_coach_1=self.coach_b,
        )
        self.assertNotEqual(tpl_a.pk, tpl_b.pk)

    def test_cross_tenant_release_and_claim_blocked(self):
        today = timezone.localdate()
        cls_a = GymClass.objects.create(gym=self.gym_a, date=today, time_label='5:30 AM', coach_1=self.coach_a)
        cls_b = GymClass.objects.create(gym=self.gym_b, date=today, time_label='5:30 AM', coach_1=self.coach_b)

        # Coach A cannot release Coach B's class or claim in Gym B
        ok_rel, _ = release_position(self.coach_a, cls_b.id, 0)
        self.assertFalse(ok_rel)
        ok_rel_scoped, _ = release_position(self.coach_a, cls_a.id, 0, gym=self.gym_b)
        self.assertFalse(ok_rel_scoped)

        cls_b.coach_1 = None
        cls_b.save(update_fields=['coach_1'])
        ok_claim, _ = claim_position(self.coach_a, cls_b.id, 0)
        self.assertFalse(ok_claim)

    def test_notifications_scoped_to_gym(self):
        today = timezone.localdate()
        cls_a = GymClass.objects.create(gym=self.gym_a, date=today, time_label='6:30 AM', coach_1=self.coach_a)

        with self.captureOnCommitCallbacks(execute=True):
            ok, _ = release_position(self.coach_a, cls_a.id, 0, schedule_url='https://example.com/g/kitsilano-fitness/')
            self.assertTrue(ok)

        self.assertEqual(len(mail.outbox), 1)
        recipients = set(mail.outbox[0].to)
        self.assertIn('coacha@example.com', recipients)
        self.assertIn('multi@example.com', recipients)
        self.assertNotIn('coachb@example.com', recipients)
        self.assertIn('[Kitsilano App]', mail.outbox[0].subject)

    def test_sync_rolling_window_isolated_per_gym(self):
        today = timezone.localdate()
        stale_date = today - timedelta(days=49)
        stale_a = GymClass.objects.create(gym=self.gym_a, date=stale_date, time_label='5:30 AM')
        stale_b = GymClass.objects.create(gym=self.gym_b, date=stale_date, time_label='5:30 AM')

        sync_rolling_window(gym=self.gym_a)
        self.assertFalse(GymClass.objects.filter(pk=stale_a.pk).exists())
        self.assertTrue(GymClass.objects.filter(pk=stale_b.pk).exists())

    def test_suspended_gym_blocks_views_and_mutations(self):
        today = timezone.localdate()
        cls_a = GymClass.objects.create(gym=self.gym_a, date=today, time_label='5:30 AM', coach_1=self.coach_a)
        self.gym_a.status = Gym.STATUS_SUSPENDED
        self.gym_a.save(update_fields=['status'])

        ok, _ = release_position(self.coach_a, cls_a.id, 0)
        self.assertFalse(ok)

        self.client.force_login(self.coach_a)
        session = self.client.session
        session[SESSION_ACTIVE_GYM_KEY] = self.gym_a.slug
        session.save()
        resp = self.client.get(reverse('schedule:my_schedule'))
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(self.client.get(reverse('schedule:api_version')).status_code, 403)

    def test_multi_gym_user_has_separate_roles_per_gym(self):
        self.client.force_login(self.multi_user)

        # In Gym A, multi_user is only a coach -> cannot access past_schedules
        session = self.client.session
        session[SESSION_ACTIVE_GYM_KEY] = self.gym_a.slug
        session.save()
        self.assertEqual(self.client.get(reverse('schedule:past_schedules')).status_code, 403)

        # In Gym B, multi_user is gym_admin -> can access past_schedules
        session = self.client.session
        session[SESSION_ACTIVE_GYM_KEY] = self.gym_b.slug
        session.save()
        self.assertEqual(self.client.get(reverse('schedule:past_schedules')).status_code, 200)

    def test_workspace_urls_and_dynamic_white_label_branding(self):
        self.client.force_login(self.multi_user)

        resp_a = self.client.get(reverse('gym_workspace:my_schedule', args=[self.gym_a.slug]))
        self.assertEqual(resp_a.status_code, 200)
        self.assertContains(resp_a, 'Kitsilano App')
        self.assertContains(resp_a, '#14532d')
        self.assertNotContains(resp_a, 'Westside App')

        resp_b = self.client.get(reverse('gym_workspace:my_schedule', args=[self.gym_b.slug]))
        self.assertEqual(resp_b.status_code, 200)
        self.assertContains(resp_b, 'Westside App')
        self.assertContains(resp_b, '#1e3a8a')
        self.assertNotContains(resp_b, 'Kitsilano App')

    def test_workspace_url_and_switch_block_unauthorized_gym(self):
        self.client.force_login(self.coach_a)
        self.assertEqual(
            self.client.get(reverse('gym_workspace:my_schedule', args=[self.gym_b.slug])).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(reverse('gyms:switch_gym', args=[self.gym_b.slug])).status_code,
            403,
        )

    def test_isolated_gym_admin_console_and_cross_tenant_404(self):
        tpl_a = ClassTemplate.objects.create(
            gym=self.gym_a,
            slug='tue-530am',
            day_of_week=1,
            row_order=1,
            time_label='5:30 AM',
        )
        self.client.force_login(self.multi_user)

        # multi_user is coach in Gym A -> 403 on Gym A admin console
        self.assertEqual(
            self.client.get(reverse('gym_workspace:admin_dashboard', args=[self.gym_a.slug])).status_code,
            403,
        )

        # multi_user is gym_admin in Gym B -> 200 on all Gym B admin console pages
        ClassTemplate.objects.create(
            gym=self.gym_b,
            slug='mon-open',
            day_of_week=0,
            row_order=1,
            time_label='5:30 AM',
            default_coach_1=None,
            default_coach_2=None,
        )
        self.assertEqual(
            self.client.get(reverse('gym_workspace:admin_dashboard', args=[self.gym_b.slug])).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(reverse('gym_workspace:admin_coaches', args=[self.gym_b.slug])).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(reverse('gym_workspace:admin_templates', args=[self.gym_b.slug])).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(reverse('gym_workspace:admin_classes', args=[self.gym_b.slug])).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(reverse('gym_workspace:admin_branding', args=[self.gym_b.slug])).status_code,
            200,
        )

        # Creating a weekly class template auto-generates slug and chronological row_order
        post_tpl = self.client.post(
            reverse('gym_workspace:admin_templates', args=[self.gym_b.slug]),
            {'day_of_week': 2, 'time_label': '6:30 AM', 'default_coach_1': self.coach_b.id},
        )
        self.assertEqual(post_tpl.status_code, 302)
        created_tpl = ClassTemplate.objects.get(gym=self.gym_b, day_of_week=2, time_label='6:30 AM')
        self.assertEqual(created_tpl.row_order, 2)
        self.assertTrue(created_tpl.slug.startswith('wed-630-am'))

        # Cannot delete Gym A's template from Gym B's admin endpoint -> 404
        del_resp = self.client.post(
            reverse('gym_workspace:admin_template_delete', args=[self.gym_b.slug, tpl_a.id])
        )
        self.assertEqual(del_resp.status_code, 404)
        self.assertTrue(ClassTemplate.objects.filter(pk=tpl_a.pk).exists())

    def test_owner_can_invite_coach_via_sms(self):
        from unittest.mock import patch

        self.client.force_login(self.multi_user)
        coaches_resp = self.client.get(reverse('gym_workspace:admin_coaches', args=[self.gym_b.slug]))
        self.assertEqual(coaches_resp.status_code, 200)
        self.assertContains(coaches_resp, 'Invite a Coach')
        self.assertContains(coaches_resp, 'Send Invite')

        with patch('schedule.notifications.send_coach_invite_sms', return_value=(True, '+16045550199')) as mock_sms:
            post_resp = self.client.post(
                reverse('gym_workspace:admin_invite_coach', args=[self.gym_b.slug]),
                {'coach_name': 'Jordan K.', 'coach_phone': '(604) 555-0199'},
            )
        self.assertEqual(post_resp.status_code, 302)
        mock_sms.assert_called_once()
        args = mock_sms.call_args[0]
        self.assertEqual(args[0], '(604) 555-0199')
        self.assertEqual(args[2], self.gym_b.name)
        self.assertIn(f'/accounts/login/?tab=register&gym={self.gym_b.slug}', args[3])

        # Even when already logged in as another user, ?tab=register opens the Create Account page
        reg_resp = self.client.get(reverse('accounts:login') + f'?tab=register&gym={self.gym_b.slug}')
        self.assertEqual(reg_resp.status_code, 200)
        self.assertContains(reg_resp, 'Create Coach Account')

        # Non-admin coach cannot invite coaches
        self.client.force_login(self.coach_b)
        forb_resp = self.client.post(
            reverse('gym_workspace:admin_invite_coach', args=[self.gym_b.slug]),
            {'coach_name': 'Jordan K.', 'coach_phone': '6045550199'},
        )
        self.assertEqual(forb_resp.status_code, 403)

    def test_bay_fore_gym_and_team_isolated_with_empty_schedule(self):
        bay_fore = Gym.objects.get(slug='bay-fore')
        self.assertEqual(bay_fore.name, 'Bay Fore')
        self.assertEqual(bay_fore.city, 'Vancouver')
        self.assertEqual(bay_fore.province_state, 'BC')
        self.assertEqual(ClassTemplate.objects.filter(gym=bay_fore).count(), 0)
        self.assertEqual(GymClass.objects.filter(gym=bay_fore).count(), 0)

        kevin = User.objects.get(username='kevin')
        jamie = User.objects.get(username='jamie')
        tony = User.objects.get(username='tony')

        self.assertEqual(
            list(GymMembership.objects.filter(user=kevin).values_list('gym__slug', flat=True)),
            ['bay-fore'],
        )
        self.assertEqual(
            list(GymMembership.objects.filter(user=jamie).values_list('gym__slug', flat=True)),
            ['bay-fore'],
        )
        self.assertEqual(
            list(GymMembership.objects.filter(user=tony).values_list('gym__slug', flat=True)),
            ['bay-fore'],
        )
        self.assertEqual(
            GymMembership.objects.get(gym=bay_fore, user=kevin).role,
            GymMembership.ROLE_ADMIN,
        )
        self.assertEqual(
            GymMembership.objects.get(gym=bay_fore, user=jamie).role,
            GymMembership.ROLE_COACH,
        )
        self.assertEqual(
            GymMembership.objects.get(gym=bay_fore, user=tony).role,
            GymMembership.ROLE_COACH,
        )

        # Kevin can access Bay Fore admin dashboard, using dedicated bay_fore templates
        self.client.force_login(kevin)
        bf_dash = self.client.get(reverse('gym_workspace:admin_dashboard', args=[bay_fore.slug]))
        self.assertEqual(bf_dash.status_code, 200)
        self.assertIn('bay_fore/gyms/admin_dashboard.html', [t.name for t in bf_dash.templates])

        bf_home = self.client.get(reverse('gym_workspace:my_schedule', args=[bay_fore.slug]))
        self.assertEqual(bf_home.status_code, 200)
        self.assertIn('bay_fore/schedule/owner_home.html', [t.name for t in bf_home.templates])

        # Other gyms (e.g., Gym B / F45) still use the shared root templates
        self.client.force_login(self.multi_user)
        b_dash = self.client.get(reverse('gym_workspace:admin_dashboard', args=[self.gym_b.slug]))
        self.assertEqual(b_dash.status_code, 200)
        self.assertIn('gyms/admin_dashboard.html', [t.name for t in b_dash.templates])

        self.client.force_login(kevin)
        self.assertIn(
            self.client.get(reverse('gym_workspace:admin_dashboard', args=[self.gym_a.slug])).status_code,
            (403, 404),
        )
