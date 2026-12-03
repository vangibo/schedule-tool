from datetime import timedelta

from django.db import migrations
from django.utils import timezone


UPDATED_ASSIGNMENTS = {
    'mon-530am': ('conor', None),
    'tue-530am': ('eric', 'tai'),
    'wed-530am': ('conor', None),
    'thu-530am': ('julian', 'eric'),
    'fri-530am': ('conor', None),
    'sat-730am': ('conor', 'cj'),
    'sun-730am': ('conor', 'corne'),
    'mon-630am': ('eric', 'conor'),
    'tue-630am': ('eric', 'tai'),
    'wed-630am': ('conor', 'jeff'),
    'thu-630am': ('julian', 'jake'),
    'fri-630am': ('conor', 'jeff'),
    'sat-845am': ('conor', 'cj'),
    'sun-845am': ('conor', 'corne'),
    'mon-730am': ('eric', 'conor'),
    'tue-730am': ('eric', 'tai'),
    'wed-730am': ('conor', 'jeff'),
    'thu-730am': ('julian', 'jake'),
    'fri-730am': ('conor', 'jeff'),
    'sat-1000am': ('conor', 'cj'),
    'sun-1000am': ('conor', 'corne'),
    'sun-1130am': ('conor', None),
    'mon-915am': ('eric', None),
    'tue-915am': ('eric', 'conor'),
    'wed-915am': ('conor', None),
    'thu-915am': ('jeff', 'jake'),
    'fri-915am': ('jeff', None),
    'sat-915am': ('conor', None),
    'mon-1215pm': ('roisin', None),
    'tue-1215pm': ('jeff', 'conor'),
    'wed-1215pm': ('conor', None),
    'thu-1215pm': ('jeff', 'jake'),
    'fri-1215pm': ('roisin', None),
    'mon-430pm': ('corne', 'cleo'),
    'tue-430pm': ('vanessa', 'cleo'),
    'wed-430pm': (None, 'roisin'),
    'thu-430pm': ('corne', 'cleo'),
    'fri-430pm': ('corne', 'cj'),
    'mon-530pm': ('corne', 'cleo'),
    'tue-530pm': ('vanessa', 'cleo'),
    'wed-530pm': (None, 'roisin'),
    'thu-530pm': ('corne', 'cleo'),
    'fri-530pm': ('corne', 'cj'),
    'tue-630pm': ('vanessa', 'cleo'),
    'thu-630pm': ('corne', 'cleo'),
}


def apply_updated_coach_schedule(apps, schema_editor):
    Gym = apps.get_model('gyms', 'Gym')
    User = apps.get_model('auth', 'User')
    ClassTemplate = apps.get_model('schedule', 'ClassTemplate')
    GymClass = apps.get_model('schedule', 'GymClass')

    pilot_gym = Gym.objects.filter(slug='f45-oak-and-broadway').first()
    if pilot_gym is None:
        return

    users_lookup = {}
    for user in User.objects.all():
        users_lookup[user.username.lower()] = user
        if user.first_name:
            users_lookup.setdefault(user.first_name.lower(), user)

    def resolve_user(key):
        return users_lookup.get(key.lower()) if key else None

    for slug, (c1_key, c2_key) in UPDATED_ASSIGNMENTS.items():
        c1 = resolve_user(c1_key)
        c2 = resolve_user(c2_key)
        ClassTemplate.objects.filter(gym=pilot_gym, slug=slug).update(
            default_coach_1=c1,
            default_coach_2=c2,
        )

    today = timezone.localdate()
    current_monday = today - timedelta(days=today.weekday())
    upcoming_mondays = [current_monday + timedelta(days=i * 7) for i in range(4)]

    for cls in GymClass.objects.select_related('template').filter(
        gym=pilot_gym,
        week_start__in=upcoming_mondays,
        template__isnull=False,
    ):
        pair = UPDATED_ASSIGNMENTS.get(cls.template.slug)
        if not pair:
            continue
        cls.coach_1 = resolve_user(pair[0])
        cls.coach_2 = resolve_user(pair[1])
        cls.coach_1_open_to_release = False
        cls.coach_2_open_to_release = False
        cls.released_by_1 = None
        cls.released_by_2 = None
        cls.save(
            update_fields=[
                'coach_1',
                'coach_2',
                'coach_1_open_to_release',
                'coach_2_open_to_release',
                'released_by_1',
                'released_by_2',
                'updated_at',
            ]
        )


def reverse_noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('schedule', '0007_gymclass_released_by_1_gymclass_released_by_2_and_more'),
    ]

    operations = [
        migrations.RunPython(apply_updated_coach_schedule, reverse_noop),
    ]
