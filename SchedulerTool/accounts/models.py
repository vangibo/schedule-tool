from django.contrib.auth.models import User
from django.db import models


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
