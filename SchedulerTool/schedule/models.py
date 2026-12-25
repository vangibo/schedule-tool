from datetime import timedelta

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models

TIME_TO_ROW_ORDER = {
    '5:30 am': 1,
    '7:30 am_wknd': 1,
    '6:30 am': 2,
    '8:30 am': 2,
    '8:45 am': 2,
    '7:30 am': 3,
    '9:30 am': 3,
    '10:00 am': 3,
    '10:30 am': 4,
    '11:30 am': 4,
    '9:15 am': 5,
    '12:15 pm': 6,
    '4:30 pm': 7,
    '5:30 pm': 8,
    '6:30 pm': 9,
}


DAY_CHOICES = [
    (0, 'Mon'),
    (1, 'Tues'),
    (2, 'Weds'),
    (3, 'Thurs'),
    (4, 'Fri'),
    (5, 'Sat'),
    (6, 'Sun'),
]


class ClassTemplate(models.Model):
    """Recurring weekly class template used to populate the rolling 4-week schedule."""

    gym = models.ForeignKey(
        'gyms.Gym',
        on_delete=models.CASCADE,
        related_name='class_templates',
    )
    slug = models.SlugField(max_length=40)
    day_of_week = models.PositiveSmallIntegerField(choices=DAY_CHOICES)
    row_order = models.PositiveSmallIntegerField(default=1)
    time_label = models.CharField(max_length=24)
    class_name = models.CharField(max_length=80, blank=True, default='')
    default_coach_1 = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='template_pos1_classes',
    )
    default_coach_2 = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='template_pos2_classes',
    )
    required_coaches = models.PositiveSmallIntegerField(
        default=2,
        choices=[(1, '1 Coach'), (2, '2 Coaches')],
    )

    class Meta:
        ordering = ['row_order', 'day_of_week']
        constraints = [
            models.UniqueConstraint(fields=['gym', 'slug'], name='uniq_gym_class_template_slug'),
        ]

    def clean(self):
        if self.default_coach_1 and self.default_coach_2 and self.default_coach_1 == self.default_coach_2:
            raise ValidationError('Coach Position 1 and Coach Position 2 must be different coaches.')

    def __str__(self):
        title = f' ({self.class_name})' if self.class_name else ''
        return f'{self.get_day_of_week_display()} · {self.time_label}{title}'


class GymClass(models.Model):
    """Concrete scheduled class instance within the rolling 4-week window."""

    gym = models.ForeignKey(
        'gyms.Gym',
        on_delete=models.CASCADE,
        related_name='classes',
    )
    week_start = models.DateField(db_index=True, help_text='Monday date of this schedule week')
    date = models.DateField(db_index=True)
    day_of_week = models.PositiveSmallIntegerField(choices=DAY_CHOICES)
    row_order = models.PositiveSmallIntegerField(default=1)
    time_label = models.CharField(max_length=24)
    class_name = models.CharField(max_length=80, blank=True, default='')
    template = models.ForeignKey(
        ClassTemplate,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='instances',
    )
    coach_1 = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='classes_pos1',
        verbose_name='Coach Position 1',
    )
    coach_2 = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='classes_pos2',
        verbose_name='Coach Position 2',
    )
    coach_1_open_to_release = models.BooleanField(default=False)
    coach_2_open_to_release = models.BooleanField(default=False)
    released_by_1 = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='released_pos1_classes',
    )
    released_by_2 = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='released_pos2_classes',
    )
    required_coaches = models.PositiveSmallIntegerField(
        default=2,
        choices=[(1, '1 Coach'), (2, '2 Coaches')],
    )
    duration_minutes = models.PositiveSmallIntegerField(default=45)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['date', 'row_order', 'time_label']
        verbose_name = 'Gym Class'
        verbose_name_plural = 'Gym Classes'
        indexes = [
            models.Index(fields=['gym', 'week_start', 'date'], name='idx_gym_week_date'),
        ]

    def clean(self):
        if self.coach_1 and self.coach_2 and self.coach_1 == self.coach_2:
            raise ValidationError('A class cannot have the same coach in both positions.')

    def save(self, *args, **kwargs):
        if self.date:
            self.day_of_week = self.date.weekday()
            self.week_start = self.date - timedelta(days=self.day_of_week)
        if self.time_label:
            norm = ' '.join(self.time_label.strip().lower().split())
            if norm == '7:30 am' and self.day_of_week >= 5:
                self.row_order = 1
            elif norm in TIME_TO_ROW_ORDER:
                self.row_order = TIME_TO_ROW_ORDER[norm]
        super().save(*args, **kwargs)

    @property
    def assigned_coaches_count(self):
        return int(self.coach_1 is not None) + int(self.coach_2 is not None)

    @property
    def needs_coach(self):
        return self.assigned_coaches_count < (self.required_coaches or 2)

    @property
    def is_fully_staffed(self):
        if self.needs_coach:
            return False
        return not (self.coach_1_open_to_release or self.coach_2_open_to_release)

    @property
    def open_positions_count(self):
        return max(0, (self.required_coaches or 2) - self.assigned_coaches_count)

    @property
    def available_positions_count(self):
        if (self.required_coaches or 2) == 1:
            if self.coach_1 is None and self.coach_2 is None:
                return 1
            return int(bool(self.coach_1 and self.coach_1_open_to_release)) + int(
                bool(self.coach_2 and self.coach_2_open_to_release)
            )
        slot1_avail = self.coach_1 is None or self.coach_1_open_to_release
        slot2_avail = self.coach_2 is None or self.coach_2_open_to_release
        return int(slot1_avail) + int(slot2_avail)

    @property
    def status(self):
        open_count = self.open_positions_count
        if open_count == 0:
            return 'green'
        if open_count == 1:
            return 'yellow'
        return 'red'

    @property
    def status_label(self):
        st = self.status
        if st == 'green':
            return 'Fully Staffed'
        if st == 'yellow':
            return '1 Position Open'
        return '2 Positions Open'

    def coach_name(self, slot_index):
        coach = self.coach_1 if slot_index == 0 else self.coach_2
        if coach is None:
            return None
        return coach.first_name or coach.username.capitalize()

    def __str__(self):
        title = f' ({self.class_name})' if self.class_name else ''
        return f'{self.date.strftime("%a, %b %d")} · {self.time_label}{title}'


class ScheduleAuditLog(models.Model):
    """Audit trail of all class releases, claims, and admin overrides."""

    ACTION_RELEASE = 'release'
    ACTION_OPEN_TO_RELEASE = 'open_to_release'
    ACTION_AUTO_REASSIGN = 'auto_reassign'
    ACTION_CLAIM = 'claim'
    ACTION_OVERRIDE = 'override'
    ACTION_CHOICES = [
        (ACTION_RELEASE, 'Release'),
        (ACTION_OPEN_TO_RELEASE, 'Open to Release'),
        (ACTION_AUTO_REASSIGN, 'Auto Reassign'),
        (ACTION_CLAIM, 'Claim'),
        (ACTION_OVERRIDE, 'Admin Override'),
    ]

    gym = models.ForeignKey(
        'gyms.Gym',
        on_delete=models.CASCADE,
        related_name='audit_logs',
    )
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    actor = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=16, choices=ACTION_CHOICES)
    summary = models.CharField(max_length=255)

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['gym', 'timestamp'], name='idx_gym_audit_ts'),
        ]

    def __str__(self):
        return f'[{self.action.upper()}] {self.summary}'
