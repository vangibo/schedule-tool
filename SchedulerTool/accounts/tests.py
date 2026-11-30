from datetime import timedelta

from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import CoachProfile, LoginToken


class TokenAuthenticationTests(TestCase):
    def test_new_email_creates_user_and_coach_and_sends_single_use_token(self):
        login_url = reverse('accounts:login')
        res = self.client.post(
            login_url,
            {
                'username': 'newcoach@example.com',
                'password': 'StrongPassword123!',
                'action': 'signin',
            },
        )
        self.assertEqual(res.status_code, 200)

        user = User.objects.get(email='newcoach@example.com')
        self.assertEqual(user.profile.role, CoachProfile.ROLE_COACH)
        self.assertEqual(len(mail.outbox), 1)

        token_obj = LoginToken.objects.get(user=user)
        verify_url = reverse('accounts:verify_token', kwargs={'token': token_obj.token})

        # First use succeeds and logs the user in
        verify_res = self.client.get(verify_url)
        self.assertEqual(verify_res.status_code, 302)
        self.assertEqual(int(self.client.session['_auth_user_id']), user.id)

        # Second use fails (single-use requirement)
        self.client.logout()
        reuse_res = self.client.get(verify_url)
        self.assertEqual(reuse_res.status_code, 302)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_expired_token_is_rejected(self):
        user = User.objects.create_user(username='expired@example.com', email='expired@example.com')
        token_obj = LoginToken.generate_for_user(user, ttl_minutes=15)
        token_obj.expires_at = timezone.now() - timedelta(minutes=1)
        token_obj.save(update_fields=['expires_at'])

        verify_url = reverse('accounts:verify_token', kwargs={'token': token_obj.token})
        res = self.client.get(verify_url)
        self.assertEqual(res.status_code, 302)
        self.assertNotIn('_auth_user_id', self.client.session)
