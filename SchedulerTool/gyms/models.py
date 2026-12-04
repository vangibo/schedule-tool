import secrets
import uuid
from datetime import timedelta

from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class Gym(models.Model):
    """Independent tenant organization (gym / fitness studio)."""

    STATUS_PENDING_SETUP = 'pending_setup'
    STATUS_ACTIVE = 'active'
    STATUS_SUSPENDED = 'suspended'
    STATUS_DEACTIVATED = 'deactivated'
    STATUS_CHOICES = [
        (STATUS_PENDING_SETUP, 'Pending Setup'),
        (STATUS_ACTIVE, 'Active'),
        (STATUS_SUSPENDED, 'Suspended'),
        (STATUS_DEACTIVATED, 'Deactivated'),
    ]

    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False, db_index=True)
    slug = models.SlugField(max_length=80, unique=True)
    name = models.CharField(max_length=120)
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default=STATUS_PENDING_SETUP, db_index=True)

    contact_email = models.EmailField(blank=True, default='')
    phone_number = models.CharField(max_length=32, blank=True, default='')
    website = models.URLField(blank=True, default='')
    country = models.CharField(max_length=80, blank=True, default='')
    province_state = models.CharField(max_length=80, blank=True, default='')
    city = models.CharField(max_length=80, blank=True, default='')
    address = models.CharField(max_length=200, blank=True, default='')
    postal_code = models.CharField(max_length=24, blank=True, default='')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    @property
    def is_operational(self):
        return self.status == self.STATUS_ACTIVE

    @property
    def location_display(self):
        parts = [p for p in (self.city, self.province_state, self.country) if p]
        return ', '.join(parts) or 'Not specified'

    @property
    def primary_admin(self):
        membership = (
            self.memberships.select_related('user')
            .filter(role=GymMembership.ROLE_ADMIN, is_primary_admin=True)
            .first()
        )
        if membership:
            return membership.user
        membership = self.memberships.select_related('user').filter(role=GymMembership.ROLE_ADMIN).first()
        return membership.user if membership else None

    def __str__(self):
        return f'{self.name} ({self.slug})'


class GymMembership(models.Model):
    """Associates a User with a Gym and defines their tenant-scoped role & status."""

    ROLE_ADMIN = 'gym_admin'
    ROLE_COACH = 'coach'
    ROLE_CHOICES = [
        (ROLE_ADMIN, 'Gym Administrator'),
        (ROLE_COACH, 'Coach'),
    ]

    STATUS_INVITED = 'invited'
    STATUS_ACTIVE = 'active'
    STATUS_SUSPENDED = 'suspended'
    STATUS_CHOICES = [
        (STATUS_INVITED, 'Invited'),
        (STATUS_ACTIVE, 'Active'),
        (STATUS_SUSPENDED, 'Suspended'),
    ]

    gym = models.ForeignKey(Gym, on_delete=models.CASCADE, related_name='memberships')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='gym_memberships')
    role = models.CharField(max_length=16, choices=ROLE_CHOICES, default=ROLE_COACH, db_index=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_ACTIVE, db_index=True)
    is_primary_admin = models.BooleanField(default=False)
    coach_color = models.CharField(max_length=16, default='#0891b2')
    phone_number = models.CharField(max_length=24, blank=True, default='')
    joined_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['gym__name', 'user__first_name', 'user__username']
        constraints = [
            models.UniqueConstraint(fields=['gym', 'user'], name='uniq_gym_user_membership'),
        ]
        indexes = [
            models.Index(fields=['gym', 'role', 'status'], name='idx_gym_role_status'),
        ]

    @property
    def is_gym_admin(self):
        return self.role == self.ROLE_ADMIN and self.status == self.STATUS_ACTIVE

    @property
    def is_active_member(self):
        return self.status == self.STATUS_ACTIVE

    @property
    def display_name(self):
        return self.user.first_name or self.user.username.capitalize()

    @property
    def initials(self):
        return self.display_name[:2].upper()

    def __str__(self):
        return f'{self.display_name} @ {self.gym.slug} ({self.role}, {self.status})'


class GymBranding(models.Model):
    """White-label visual identity for a Gym."""

    gym = models.OneToOneField(Gym, on_delete=models.CASCADE, related_name='branding')
    app_title = models.CharField(max_length=80, default='Gym Scheduler')
    tagline = models.CharField(max_length=120, blank=True, default='COACH COVERAGE')
    logo_url = models.URLField(blank=True, default='')
    primary_color = models.CharField(max_length=16, default='#1e293b')
    secondary_color = models.CharField(max_length=16, default='#0f172a')
    accent_color = models.CharField(max_length=16, default='#2563eb')

    def __str__(self):
        return f'Branding({self.gym.slug}: {self.app_title})'


class GymConfiguration(models.Model):
    """Operational and scheduling configuration for a Gym."""

    gym = models.OneToOneField(Gym, on_delete=models.CASCADE, related_name='configuration')
    timezone = models.CharField(max_length=64, default='America/Los_Angeles')
    location_count = models.PositiveSmallIntegerField(default=1)
    default_coaches_per_class = models.PositiveSmallIntegerField(default=2)
    enable_shift_releases = models.BooleanField(default=True)
    enable_shift_claims = models.BooleanField(default=True)
    require_claim_approval = models.BooleanField(default=False)
    min_release_notice_hours = models.PositiveIntegerField(default=0)
    operating_hours = models.JSONField(default=dict, blank=True)
    default_class_categories = models.JSONField(default=list, blank=True)
    past_weeks_retention = models.PositiveSmallIntegerField(default=4)
    upcoming_weeks_horizon = models.PositiveSmallIntegerField(default=4)

    def __str__(self):
        return f'Config({self.gym.slug}, {self.timezone})'


class GymLocation(models.Model):
    """Physical location belonging to a Gym."""

    gym = models.ForeignKey(Gym, on_delete=models.CASCADE, related_name='locations')
    name = models.CharField(max_length=120)
    address = models.CharField(max_length=200, blank=True, default='')
    is_primary = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-is_primary', 'name']

    def __str__(self):
        return f'{self.name} ({self.gym.slug})'


class ClassCategory(models.Model):
    """Class category/type configured for a Gym."""

    gym = models.ForeignKey(Gym, on_delete=models.CASCADE, related_name='class_categories')
    name = models.CharField(max_length=80)
    color = models.CharField(max_length=16, default='#2563eb')
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Class Categories'
        constraints = [
            models.UniqueConstraint(fields=['gym', 'name'], name='uniq_gym_class_category'),
        ]

    def __str__(self):
        return f'{self.name} ({self.gym.slug})'


class GymSubscription(models.Model):
    """Commercial subscription record for a Gym (billing-ready)."""

    PLAN_PILOT = 'pilot'
    PLAN_STARTER = 'starter'
    PLAN_GROWTH = 'growth'
    PLAN_ENTERPRISE = 'enterprise'
    PLAN_CHOICES = [
        (PLAN_PILOT, 'Pilot'),
        (PLAN_STARTER, 'Starter'),
        (PLAN_GROWTH, 'Growth'),
        (PLAN_ENTERPRISE, 'Enterprise'),
    ]

    STATUS_TRIAL = 'trial'
    STATUS_ACTIVE = 'active'
    STATUS_PAST_DUE = 'past_due'
    STATUS_SUSPENDED = 'suspended'
    STATUS_CANCELLED = 'cancelled'
    STATUS_CHOICES = [
        (STATUS_TRIAL, 'Trial'),
        (STATUS_ACTIVE, 'Active'),
        (STATUS_PAST_DUE, 'Past Due'),
        (STATUS_SUSPENDED, 'Suspended'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]

    gym = models.OneToOneField(Gym, on_delete=models.CASCADE, related_name='subscription')
    plan = models.CharField(max_length=24, choices=PLAN_CHOICES, default=PLAN_STARTER)
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default=STATUS_TRIAL)
    monthly_price_cents = models.PositiveIntegerField(default=0)
    billing_notes = models.TextField(blank=True, default='')
    started_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def monthly_price_dollars(self):
        return self.monthly_price_cents / 100.0

    def __str__(self):
        return f'Subscription({self.gym.slug}: {self.plan} / {self.status})'


class GymInvitation(models.Model):
    """Single-use invitation allowing a gym admin or coach to join a Gym securely."""

    gym = models.ForeignKey(Gym, on_delete=models.CASCADE, related_name='invitations')
    email = models.EmailField(db_index=True)
    first_name = models.CharField(max_length=80, blank=True, default='')
    last_name = models.CharField(max_length=80, blank=True, default='')
    phone_number = models.CharField(max_length=24, blank=True, default='')
    role = models.CharField(max_length=16, choices=GymMembership.ROLE_CHOICES, default=GymMembership.ROLE_COACH)
    token = models.CharField(max_length=64, unique=True, db_index=True)
    invited_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='sent_gym_invitations',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    accepted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    @classmethod
    def create_invitation(
        cls,
        gym,
        email,
        role=GymMembership.ROLE_COACH,
        first_name='',
        last_name='',
        phone_number='',
        invited_by=None,
        ttl_days=7,
    ):
        return cls.objects.create(
            gym=gym,
            email=email.strip().lower(),
            role=role,
            first_name=first_name.strip(),
            last_name=last_name.strip(),
            phone_number=phone_number.strip(),
            token=secrets.token_urlsafe(32),
            invited_by=invited_by,
            expires_at=timezone.now() + timedelta(days=ttl_days),
        )

    @property
    def is_expired(self):
        return timezone.now() >= self.expires_at

    @property
    def is_accepted(self):
        return self.accepted_at is not None

    @property
    def is_valid(self):
        return not self.is_accepted and not self.is_expired

    def __str__(self):
        return f'Invite({self.email} -> {self.gym.slug} as {self.role})'


class CoachAvailability(models.Model):
    """Per-gym recurring availability preferences for a coach."""

    DAY_CHOICES = [
        (0, 'Mon'),
        (1, 'Tues'),
        (2, 'Weds'),
        (3, 'Thurs'),
        (4, 'Fri'),
        (5, 'Sat'),
        (6, 'Sun'),
    ]

    gym = models.ForeignKey(Gym, on_delete=models.CASCADE, related_name='coach_availabilities')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='gym_availabilities')
    day_of_week = models.PositiveSmallIntegerField(choices=DAY_CHOICES)
    start_time = models.TimeField(null=True, blank=True)
    end_time = models.TimeField(null=True, blank=True)
    is_available = models.BooleanField(default=True)
    notes = models.CharField(max_length=200, blank=True, default='')

    class Meta:
        ordering = ['day_of_week', 'start_time']
        verbose_name_plural = 'Coach Availabilities'

    def __str__(self):
        return f'{self.user.username} @ {self.gym.slug} ({self.get_day_of_week_display()})'


class CoachVacation(models.Model):
    """Per-gym scheduled vacation / time-off date range for a coach (inclusive)."""

    gym = models.ForeignKey(Gym, on_delete=models.CASCADE, related_name='coach_vacations')
    coach = models.ForeignKey(User, on_delete=models.CASCADE, related_name='gym_vacations')
    start_date = models.DateField(db_index=True)
    end_date = models.DateField(db_index=True)
    note = models.CharField(max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['start_date', 'end_date', 'coach__first_name', 'coach__username']
        indexes = [
            models.Index(fields=['gym', 'start_date', 'end_date'], name='idx_vac_gym_dates'),
            models.Index(fields=['gym', 'coach', 'start_date', 'end_date'], name='idx_vac_gym_coach_dates'),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(end_date__gte=models.F('start_date')),
                name='chk_coach_vacation_date_order',
            ),
        ]

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError('End date must be on or after start date.')

    def covers_date(self, target_date):
        return self.start_date <= target_date <= self.end_date

    @property
    def day_count(self):
        return (self.end_date - self.start_date).days + 1

    def __str__(self):
        return f'{self.coach.username} @ {self.gym.slug} ({self.start_date} to {self.end_date})'
