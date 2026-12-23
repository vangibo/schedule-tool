from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from gyms.models import Gym, GymInvitation, GymMembership
from gyms.tenancy import PILOT_GYM_SLUG


class PlatformDashboardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.platform_admin = User.objects.create_superuser(
            username='vanessa_owner',
            email='vanessa.gibeault@gmail.com',
            password='supersecretpassword',
        )
        cls.other_superuser_gym_admin = User.objects.create_superuser(
            username='eric_f45',
            email='oakandbroadway@f45training.com',
            password='password123',
        )
        cls.gym_admin = User.objects.create_user(
            username='gym_mgr',
            email='mgr@example.com',
            password='password123',
            is_staff=True,
            is_superuser=False,
        )
        cls.pilot_gym = Gym.objects.get(slug=PILOT_GYM_SLUG)
        GymMembership.objects.create(
            gym=cls.pilot_gym,
            user=cls.other_superuser_gym_admin,
            role=GymMembership.ROLE_ADMIN,
            status=GymMembership.STATUS_ACTIVE,
        )
        GymMembership.objects.create(
            gym=cls.pilot_gym,
            user=cls.gym_admin,
            role=GymMembership.ROLE_ADMIN,
            status=GymMembership.STATUS_ACTIVE,
        )
        cls.coach = User.objects.create_user(
            username='regular_coach',
            email='coach@example.com',
            password='password123',
        )

    def test_platform_dashboard_restricted_to_platform_admin(self):
        # Unauthenticated redirects to login
        self.assertEqual(self.client.get(reverse('platform_dashboard:overview')).status_code, 302)

        # Gym admin (non-superuser) and coach both get 403 Forbidden
        self.client.force_login(self.gym_admin)
        self.assertEqual(self.client.get(reverse('platform_dashboard:overview')).status_code, 403)
        self.assertEqual(self.client.get(reverse('platform_dashboard:gyms_list')).status_code, 403)
        self.assertEqual(self.client.get(reverse('platform_dashboard:gym_create')).status_code, 403)

        self.client.force_login(self.coach)
        self.assertEqual(self.client.get(reverse('platform_dashboard:overview')).status_code, 403)

        # Another superuser who is a gym admin (not vanessa.gibeault@gmail.com) gets 403 Forbidden
        self.client.force_login(self.other_superuser_gym_admin)
        self.assertEqual(self.client.get(reverse('platform_dashboard:overview')).status_code, 403)
        self.assertEqual(self.client.get(reverse('platform_dashboard:gyms_list')).status_code, 403)
        gym_resp = self.client.get(reverse('gym_workspace:my_schedule', args=[PILOT_GYM_SLUG]))
        self.assertEqual(gym_resp.status_code, 200)
        self.assertNotContains(gym_resp, 'Spotter Platform')

        # Only vanessa.gibeault@gmail.com gets 200 OK
        self.client.force_login(self.platform_admin)
        self.assertEqual(self.client.get(reverse('platform_dashboard:overview')).status_code, 200)
        self.assertEqual(self.client.get(reverse('platform_dashboard:gyms_list')).status_code, 200)
        self.assertEqual(self.client.get(reverse('platform_dashboard:settings')).status_code, 200)

    def test_add_new_gym_onboarding_workflow(self):
        self.client.force_login(self.platform_admin)
        payload = {
            'name': 'Kitsilano Fitness',
            'contact_email': 'hello@kitsfitness.ca',
            'phone_number': '+16045550101',
            'website': 'https://kitsfitness.ca',
            'country': 'Canada',
            'province_state': 'BC',
            'city': 'Vancouver',
            'address': '2100 W 4th Ave',
            'postal_code': 'V6K 1N6',
            'app_title': 'Kitsilano Scheduler',
            'tagline': 'KITSILANO FITNESS',
            'primary_color': '#14532d',
            'secondary_color': '#052e16',
            'accent_color': '#16a34a',
            'admin_first_name': 'Alex',
            'admin_last_name': 'Morgan',
            'admin_email': 'alex@kitsfitness.ca',
            'admin_phone': '+16045550199',
            'location_count': 2,
            'default_coaches_per_class': 2,
            'enable_shift_releases': 'on',
            'enable_shift_claims': 'on',
            'min_release_notice_hours': 12,
            'operating_hours': 'Mon-Sun 6am-8pm',
            'timezone': 'America/Vancouver',
            'default_class_categories': 'Strength, Conditioning',
            'subscription_plan': 'growth',
            'subscription_status': 'active',
            'monthly_price_cents': 14900,
            'initial_status': 'active',
        }
        resp = self.client.post(reverse('platform_dashboard:gym_create'), data=payload)
        self.assertEqual(resp.status_code, 302)

        gym = Gym.objects.get(slug='kitsilano-fitness')
        self.assertEqual(gym.name, 'Kitsilano Fitness')
        self.assertEqual(gym.branding.primary_color, '#14532d')
        self.assertEqual(gym.configuration.timezone, 'America/Vancouver')
        self.assertEqual(gym.configuration.min_release_notice_hours, 12)
        self.assertEqual(gym.subscription.plan, 'growth')
        self.assertEqual(gym.class_categories.count(), 2)

        invite = GymInvitation.objects.get(gym=gym, email='alex@kitsfitness.ca')
        self.assertEqual(invite.role, GymMembership.ROLE_ADMIN)
        self.assertFalse(User.objects.filter(email='alex@kitsfitness.ca').exists())

        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(f'/accounts/invite/{invite.token}/', mail.outbox[0].body)

    def test_gym_suspend_reactivate_edit_and_search(self):
        self.client.force_login(self.platform_admin)

        # Suspend pilot gym
        resp = self.client.post(
            reverse('platform_dashboard:gym_status', args=[PILOT_GYM_SLUG]),
            data={'status': Gym.STATUS_SUSPENDED},
        )
        self.assertEqual(resp.status_code, 302)
        self.pilot_gym.refresh_from_db()
        self.assertEqual(self.pilot_gym.status, Gym.STATUS_SUSPENDED)

        # Reactivate pilot gym
        self.client.post(
            reverse('platform_dashboard:gym_status', args=[PILOT_GYM_SLUG]),
            data={'status': Gym.STATUS_ACTIVE},
        )
        self.pilot_gym.refresh_from_db()
        self.assertEqual(self.pilot_gym.status, Gym.STATUS_ACTIVE)

        # Filter gyms table
        search_resp = self.client.get(reverse('platform_dashboard:gyms_list'), {'q': 'Oak & Broadway'})
        self.assertEqual(search_resp.status_code, 200)
        self.assertContains(search_resp, 'F45 Oak &amp; Broadway')

    def test_cloud_and_fleet_topology_page_and_api(self):
        # Regular coach cannot access topology page or API
        self.client.force_login(self.coach)
        self.assertEqual(self.client.get(reverse('platform_dashboard:topology')).status_code, 403)
        self.assertEqual(self.client.get(reverse('platform_dashboard:api_network_topology')).status_code, 403)
        self.assertEqual(self.client.post(reverse('platform_dashboard:api_network_scan')).status_code, 403)

        # Platform owner can view topology page and fetch/scan JSON
        self.client.force_login(self.platform_admin)
        page_resp = self.client.get(reverse('platform_dashboard:topology'))
        self.assertEqual(page_resp.status_code, 200)
        self.assertContains(page_resp, 'Cloud &amp; Fleet Topology')
        self.assertContains(page_resp, 'Fleet Map')
        self.assertContains(page_resp, 'Cloud Services')

        topo_resp = self.client.get(reverse('platform_dashboard:api_network_topology'))
        self.assertEqual(topo_resp.status_code, 200)
        data = topo_resp.json()
        for key in ('scanned_at', 'host', 'projects', 'instances', 'nodes', 'domains', 'regions', 'summary'):
            self.assertIn(key, data)
        inst_names = {i['name'] for i in data['instances']}
        self.assertIn('F45 Oak & Broadway', inst_names)
        self.assertIn('Bay Fore', inst_names)

        scan_resp = self.client.post(reverse('platform_dashboard:api_network_scan'))
        self.assertEqual(scan_resp.status_code, 200)
        self.assertIn('summary', scan_resp.json())

        # Second superuser murphy_admin (murphymiu@gmail.com) can also access /platform/
        murphy_admin = User.objects.get(username='murphy_admin')
        self.assertTrue(murphy_admin.is_superuser)
        self.client.force_login(murphy_admin)
        self.assertEqual(self.client.get(reverse('platform_dashboard:overview')).status_code, 200)
        self.assertEqual(self.client.get(reverse('platform_dashboard:topology')).status_code, 200)
