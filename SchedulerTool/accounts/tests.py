from datetime import timedelta

from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import CoachProfile, LoginToken


class TokenAuthenticationTests(TestCase):
    def test_custom_username_registration_requires_approval_before_login(self):
        login_url = reverse('accounts:login')
        res = self.client.post(
            login_url,
            {
                'reg_username': 'alexcoach',
                'reg_email': 'alex@example.com',
                'reg_password': 'StrongPassword123!',
                'action': 'register',
            },
        )
        self.assertEqual(res.status_code, 200)

        user = User.objects.get(username='alexcoach')
        self.assertEqual(user.email, 'alex@example.com')
        self.assertEqual(user.profile.role, CoachProfile.ROLE_COACH)
        self.assertFalse(user.profile.is_approved)
        self.assertNotIn('_auth_user_id', self.client.session)

        # Unapproved user cannot log in with their chosen username & password
        res_pw = self.client.post(
            login_url,
            {
                'username': 'alexcoach',
                'password': 'StrongPassword123!',
                'action': 'signin',
            },
        )
        self.assertEqual(res_pw.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

        # Admin approves the coach
        user.profile.is_approved = True
        user.profile.save(update_fields=['is_approved'])

        # Now coach can sign in with their chosen username & password
        res_ok = self.client.post(
            login_url,
            {
                'username': 'alexcoach',
                'password': 'StrongPassword123!',
                'action': 'signin',
            },
        )
        self.assertEqual(res_ok.status_code, 302)
        self.assertEqual(int(self.client.session['_auth_user_id']), user.id)
        self.client.logout()

        # And coach can also use a 15-min single-use login link
        res_link = self.client.post(
            login_url,
            {
                'username': 'alex@example.com',
                'action': 'magic_link',
            },
        )
        self.assertEqual(res_link.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)

        token_obj = LoginToken.objects.get(user=user)
        verify_url = reverse('accounts:verify_token', kwargs={'token': token_obj.token})

        verify_res = self.client.get(verify_url)
        self.assertEqual(verify_res.status_code, 302)
        self.assertEqual(int(self.client.session['_auth_user_id']), user.id)

        # Second use fails (single-use requirement)
        self.client.logout()
        reuse_res = self.client.get(verify_url)
        self.assertEqual(reuse_res.status_code, 302)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_expired_token_is_rejected(self):
        user = User.objects.create_user(username='expiredcoach', email='expired@example.com')
        CoachProfile.objects.create(user=user, role=CoachProfile.ROLE_COACH, is_approved=True)
        token_obj = LoginToken.generate_for_user(user, ttl_minutes=15)
        token_obj.expires_at = timezone.now() - timedelta(minutes=1)
        token_obj.save(update_fields=['expires_at'])

        verify_url = reverse('accounts:verify_token', kwargs={'token': token_obj.token})
        res = self.client.get(verify_url)
        self.assertEqual(res.status_code, 302)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_password_reset_flow_renders_and_sends_email(self):
        User.objects.create_user(username='resetcoach', email='reset@example.com', password='OldPassword123!')
        reset_url = reverse('accounts:password_reset')
        self.assertEqual(self.client.get(reset_url).status_code, 200)

        res = self.client.post(reset_url, {'email': 'reset@example.com'})
        self.assertEqual(res.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Password reset', mail.outbox[0].subject)


class InvitationAndMultiGymOnboardingTests(TestCase):
    def test_new_gym_admin_accepts_invitation_and_activates_pending_gym(self):
        from gyms.models import Gym, GymBranding, GymConfiguration, GymInvitation, GymMembership

        gym = Gym.objects.create(slug='north-shore', name='North Shore Barbell', status=Gym.STATUS_PENDING_SETUP)
        GymBranding.objects.create(gym=gym, app_title='North Shore App', primary_color='#0f172a', accent_color='#e11d48')
        GymConfiguration.objects.create(gym=gym)

        invite = GymInvitation.create_invitation(
            gym=gym,
            email='founder@northshore.ca',
            role=GymMembership.ROLE_ADMIN,
            first_name='Taylor',
            last_name='Reed',
        )
        invite_url = reverse('accounts:accept_invitation', args=[invite.token])

        # Branded invitation page renders
        get_res = self.client.get(invite_url)
        self.assertEqual(get_res.status_code, 200)
        self.assertContains(get_res, 'North Shore App')

        # Admin sets their own credentials
        post_res = self.client.post(
            invite_url,
            {
                'username': 'taylor_ns',
                'password': 'VeryStrongPassword99!',
                'password_confirm': 'VeryStrongPassword99!',
            },
        )
        self.assertRedirects(post_res, reverse('gym_workspace:my_schedule', args=[gym.slug]))

        gym.refresh_from_db()
        invite.refresh_from_db()
        self.assertEqual(gym.status, Gym.STATUS_ACTIVE)
        self.assertIsNotNone(invite.accepted_at)

        user = User.objects.get(username='taylor_ns')
        membership = GymMembership.objects.get(gym=gym, user=user)
        self.assertEqual(membership.role, GymMembership.ROLE_ADMIN)
        self.assertTrue(membership.is_primary_admin)

        # Single-use invite cannot be reused
        self.assertEqual(self.client.get(invite_url).status_code, 410)

    def test_existing_coach_invited_to_second_gym_links_without_duplicate_user(self):
        from gyms.models import Gym, GymConfiguration, GymInvitation, GymMembership

        gym_a = Gym.objects.create(slug='gym-one', name='Gym One', status=Gym.STATUS_ACTIVE)
        GymConfiguration.objects.create(gym=gym_a)
        gym_b = Gym.objects.create(slug='gym-two', name='Gym Two', status=Gym.STATUS_ACTIVE)
        GymConfiguration.objects.create(gym=gym_b)

        coach = User.objects.create_user(
            username='sharedcoach',
            email='shared@example.com',
            password='SharedPassword123!',
            first_name='Jordan',
        )
        GymMembership.objects.create(gym=gym_a, user=coach, role=GymMembership.ROLE_COACH, status=GymMembership.STATUS_ACTIVE)

        invite = GymInvitation.create_invitation(
            gym=gym_b,
            email='shared@example.com',
            role=GymMembership.ROLE_COACH,
        )
        invite_url = reverse('accounts:accept_invitation', args=[invite.token])

        res = self.client.post(invite_url, {'password': 'SharedPassword123!'})
        self.assertRedirects(res, reverse('gym_workspace:my_schedule', args=[gym_b.slug]))

        # Still only 1 User account, now with 2 GymMemberships
        self.assertEqual(User.objects.filter(email='shared@example.com').count(), 1)
        self.assertEqual(GymMembership.objects.filter(user=coach, status=GymMembership.STATUS_ACTIVE).count(), 2)

        # Signing in with >1 gyms routes to workspace selector
        self.client.logout()
        login_res = self.client.post(
            reverse('accounts:login'),
            {'username': 'shared@example.com', 'password': 'SharedPassword123!', 'action': 'signin'},
        )
        self.assertRedirects(login_res, reverse('accounts:workspaces'))
