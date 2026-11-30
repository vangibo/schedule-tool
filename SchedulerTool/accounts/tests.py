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
