from datetime import timedelta
from django.db import transaction
from django.utils import timezone

from gyms.models import Gym, GymMembership
from gyms.tenancy import PILOT_GYM_SLUG
from .models import ClassTemplate, GymClass, ScheduleAuditLog
from .notifications import notify_coverage_event

TIME_ROWS = [
    {'row_order': 1, 'weekday_time': '5:30 AM', 'weekend_time': '7:30 AM'},
    {'row_order': 2, 'weekday_time': '6:30 AM', 'weekend_time': '8:45 AM'},
    {'row_order': 3, 'weekday_time': '7:30 AM', 'weekend_time': '10:00 AM'},
    {'row_order': 4, 'weekday_time': None, 'weekend_time': '11:30 AM'},
    {'row_order': 5, 'weekday_time': '9:15 AM', 'weekend_time': None},
    {'row_order': 6, 'weekday_time': '12:15 PM', 'weekend_time': None},
    {'row_order': 7, 'weekday_time': '4:30 PM', 'weekend_time': None},
    {'row_order': 8, 'weekday_time': '5:30 PM', 'weekend_time': None},
    {'row_order': 9, 'weekday_time': '6:30 PM', 'weekend_time': None},
]


def get_monday_of_current_week(ref_date=None):
    today = ref_date or timezone.localdate()
    return today - timedelta(days=today.weekday())


def get_rolling_weeks(count=4):
    base_monday = get_monday_of_current_week()
    weeks = []
    for idx in range(count):
        monday = base_monday + timedelta(days=idx * 7)
        sunday = monday + timedelta(days=6)
        days = []
        for offset in range(7):
            dt = monday + timedelta(days=offset)
            days.append(
                {
                    'day_of_week': offset,
                    'date': dt,
                    'short_label': dt.strftime('%a %#d') if hasattr(dt, 'strftime') else str(dt),
                    'header_label': f"{['Mon', 'Tues', 'Weds', 'Thurs', 'Fri', 'Sat', 'Sun'][offset]} {dt.day}",
                    'full_label': dt.strftime('%a, %b ') + str(dt.day),
                }
            )
        weeks.append(
            {
                'week_key': monday.isoformat(),
                'week_start': monday,
                'week_number': idx + 1,
                'title': 'Week 1 (This Week)' if idx == 0 else f'Week {idx + 1}',
                'range_label': f'{monday.strftime("%b")} {monday.day} – {sunday.strftime("%b")} {sunday.day}',
                'days': days,
            }
        )
    return weeks


def get_past_weeks(count=4):
    """Return the previous `count` completed weeks (most recent first)."""
    base_monday = get_monday_of_current_week()
    weeks = []
    for idx in range(1, count + 1):
        monday = base_monday - timedelta(days=idx * 7)
        sunday = monday + timedelta(days=6)
        days = []
        for offset in range(7):
            dt = monday + timedelta(days=offset)
            days.append(
                {
                    'day_of_week': offset,
                    'date': dt,
                    'short_label': dt.strftime('%a %#d') if hasattr(dt, 'strftime') else str(dt),
                    'header_label': f"{['Mon', 'Tues', 'Weds', 'Thurs', 'Fri', 'Sat', 'Sun'][offset]} {dt.day}",
                    'full_label': dt.strftime('%a, %b ') + str(dt.day),
                }
            )
        weeks.append(
            {
                'week_key': monday.isoformat(),
                'week_start': monday,
                'week_number': idx,
                'title': 'Last Week' if idx == 1 else f'{idx} Weeks Ago',
                'range_label': f'{monday.strftime("%b")} {monday.day} – {sunday.strftime("%b")} {sunday.day}',
                'days': days,
            }
        )
    return weeks


def _resolve_default_gym(gym=None):
    if gym is not None:
        return gym
    return Gym.objects.filter(slug=PILOT_GYM_SLUG).first() or Gym.objects.first()


@transaction.atomic
def sync_rolling_window(gym=None):
    """Keep a single gym's schedule synchronized with its past & upcoming rolling windows."""
    gym = _resolve_default_gym(gym)
    if gym is None:
        return get_rolling_weeks(4)

    config = getattr(gym, 'configuration', None)
    past_count = config.past_weeks_retention if config else 4
    upcoming_count = config.upcoming_weeks_horizon if config else 4

    weeks = get_rolling_weeks(upcoming_count)
    past_weeks = get_past_weeks(past_count)
    retained_mondays = {w['week_start'] for w in weeks} | {w['week_start'] for w in past_weeks}

    # Only prune weeks older than retention window for THIS gym
    GymClass.objects.filter(gym=gym).exclude(week_start__in=retained_mondays).delete()

    templates = list(
        ClassTemplate.objects.filter(gym=gym).select_related('default_coach_1', 'default_coach_2')
    )
    if not templates:
        return weeks

    existing_weeks = set(GymClass.objects.filter(gym=gym).values_list('week_start', flat=True).distinct())
    to_create = []
    for w in weeks:
        if w['week_start'] not in existing_weeks:
            for tpl in templates:
                class_date = w['week_start'] + timedelta(days=tpl.day_of_week)
                to_create.append(
                    GymClass(
                        gym=gym,
                        week_start=w['week_start'],
                        date=class_date,
                        day_of_week=tpl.day_of_week,
                        row_order=tpl.row_order,
                        time_label=tpl.time_label,
                        class_name=tpl.class_name,
                        template=tpl,
                        coach_1=tpl.default_coach_1,
                        coach_2=tpl.default_coach_2,
                    )
                )

    if to_create:
        GymClass.objects.bulk_create(to_create)

    return weeks


def is_coach_user(user, gym=None):
    if not user or not user.is_authenticated:
        return False
    if gym is not None:
        return GymMembership.objects.filter(
            gym=gym,
            user=user,
            status=GymMembership.STATUS_ACTIVE,
        ).exists()
    if user.is_superuser:
        return True
    profile = getattr(user, 'profile', None)
    return profile is not None and profile.is_account_approved


@transaction.atomic
def release_position(user, class_id, slot_index, schedule_url=None, gym=None):
    qs = GymClass.objects.select_for_update().select_related('gym')
    if gym is not None:
        qs = qs.filter(gym=gym)
    cls = qs.filter(pk=class_id).first()
    if cls is None:
        return False, 'Class not found.'

    if cls.gym.status != Gym.STATUS_ACTIVE:
        return False, 'This gym workspace is currently inactive.'

    config = getattr(cls.gym, 'configuration', None)
    if config is not None and not config.enable_shift_releases:
        return False, 'Shift releases are disabled for this gym.'

    if not is_coach_user(user, gym=cls.gym):
        return False, 'Only active members of this gym can release their assigned classes.'

    field = 'coach_1' if slot_index == 0 else 'coach_2'
    open_field = 'coach_1_open_to_release' if slot_index == 0 else 'coach_2_open_to_release'
    if getattr(cls, field) != user:
        return False, 'You can only release a coaching position assigned to you.'

    setattr(cls, field, None)
    setattr(cls, open_field, False)
    cls.save(update_fields=[field, open_field, 'updated_at'])

    actor_name = user.first_name or user.username.capitalize()
    summary = f'{actor_name} released Coach {slot_index + 1} for {cls}'
    ScheduleAuditLog.objects.create(
        gym=cls.gym,
        actor=user,
        action=ScheduleAuditLog.ACTION_RELEASE,
        summary=summary,
    )
    transaction.on_commit(lambda: notify_coverage_event('release', cls, user, slot_index, summary, schedule_url=schedule_url))
    return True, summary


@transaction.atomic
def toggle_open_to_release(user, class_id, slot_index, gym=None):
    """Mark or unmark an assigned position as 'Open to release' without removing the coach."""
    qs = GymClass.objects.select_for_update().select_related('gym')
    if gym is not None:
        qs = qs.filter(gym=gym)
    cls = qs.filter(pk=class_id).first()
    if cls is None:
        return False, 'Class not found.'

    if cls.gym.status != Gym.STATUS_ACTIVE:
        return False, 'This gym workspace is currently inactive.'

    config = getattr(cls.gym, 'configuration', None)
    if config is not None and not config.enable_shift_releases:
        return False, 'Shift releases are disabled for this gym.'

    if not is_coach_user(user, gym=cls.gym):
        return False, 'Only active members of this gym can update their assigned classes.'

    field = 'coach_1' if slot_index == 0 else 'coach_2'
    open_field = 'coach_1_open_to_release' if slot_index == 0 else 'coach_2_open_to_release'
    if getattr(cls, field) != user:
        return False, 'You can only mark a coaching position assigned to you.'

    new_state = not getattr(cls, open_field)
    setattr(cls, open_field, new_state)
    cls.save(update_fields=[open_field, 'updated_at'])

    actor_name = user.first_name or user.username.capitalize()
    state_label = 'marked Open to Release' if new_state else 'cancelled Open to Release for'
    summary = f'{actor_name} {state_label} Coach {slot_index + 1} for {cls}'
    ScheduleAuditLog.objects.create(
        gym=cls.gym,
        actor=user,
        action=ScheduleAuditLog.ACTION_OPEN_TO_RELEASE,
        summary=summary,
    )
    return True, summary


@transaction.atomic
def claim_position(user, class_id, slot_index, gym=None):
    qs = GymClass.objects.select_for_update().select_related('gym')
    if gym is not None:
        qs = qs.filter(gym=gym)
    cls = qs.filter(pk=class_id).first()
    if cls is None:
        return False, 'Class not found.'

    if cls.gym.status != Gym.STATUS_ACTIVE:
        return False, 'This gym workspace is currently inactive.'

    config = getattr(cls.gym, 'configuration', None)
    if config is not None and not config.enable_shift_claims:
        return False, 'Shift claims are disabled for this gym.'

    if not is_coach_user(user, gym=cls.gym):
        return False, 'Only active members of this gym can claim available classes.'

    field = 'coach_1' if slot_index == 0 else 'coach_2'
    other_field = 'coach_2' if slot_index == 0 else 'coach_1'
    open_field = 'coach_1_open_to_release' if slot_index == 0 else 'coach_2_open_to_release'

    current_coach = getattr(cls, field)
    is_open_to_release = bool(getattr(cls, open_field))

    if current_coach == user:
        return False, 'You are already assigned to this position.'
    if current_coach is not None and not is_open_to_release:
        return False, 'This position has already been claimed by another coach.'
    if getattr(cls, other_field) == user:
        return False, 'You are already assigned to the other position in this class.'

    setattr(cls, field, user)
    setattr(cls, open_field, False)
    cls.save(update_fields=[field, open_field, 'updated_at'])

    actor_name = user.first_name or user.username.capitalize()
    summary = f'{actor_name} claimed Coach {slot_index + 1} for {cls}'
    ScheduleAuditLog.objects.create(
        gym=cls.gym,
        actor=user,
        action=ScheduleAuditLog.ACTION_CLAIM,
        summary=summary,
    )
    transaction.on_commit(lambda: notify_coverage_event('claim', cls, user, slot_index, summary))
    return True, summary
