import secrets
from datetime import timedelta

from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class CoachProfile(models.Model):
    """Stores role and display color for each gym user (Owner or Coach)."""

    ROLE_OWNER = 'owner'
    ROLE_COACH = 'coach'
    ROLE_CHOICES = [
        (ROLE_OWNER, 'Gym Owner / Admin'),
        (ROLE_COACH, 'Coach'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=16, choices=ROLE_CHOICES, default=ROLE_COACH)
    color = models.CharField(max_length=16, default='#0891b2')
    phone_number = models.CharField(
        max_length=24,
        blank=True,
        default='',
        help_text='E.164 format for SMS alerts, e.g. +16045551234',
    )
    is_approved = models.BooleanField(
        default=False,
        help_text='Must be approved by an admin/owner before the coach can sign in and claim classes.',
    )

    class Meta:
        ordering = ['user__first_name', 'user__username']

    def __str__(self):
        return f'{self.display_name} ({self.get_role_display()})'

    @property
    def display_name(self):
        return self.user.first_name or self.user.username.capitalize()

    @property
    def initials(self):
        return self.display_name[:2].upper()

    @property
    def is_owner(self):
        return self.role == self.ROLE_OWNER or self.user.is_superuser

    @property
    def is_account_approved(self):
        return self.is_owner or self.is_approved


class LoginToken(models.Model):
    """Single-use, 15-minute expiring authentication token."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='login_tokens')
    token = models.CharField(max_length=64, unique=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    @classmethod
    def generate_for_user(cls, user, ttl_minutes=15):
        return cls.objects.create(
            user=user,
            token=secrets.token_urlsafe(32),
            expires_at=timezone.now() + timedelta(minutes=ttl_minutes),
        )

    @property
    def is_expired(self):
        return timezone.now() >= self.expires_at

    @property
    def is_used(self):
        return self.used_at is not None

    def __str__(self):
        status = 'used' if self.is_used else ('expired' if self.is_expired else 'active')
        return f'LoginToken({self.user.email or self.user.username}, {status})'
