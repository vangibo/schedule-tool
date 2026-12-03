from datetime import timedelta

from django.db import migrations
from django.utils import timezone


SUNDAY_TIME_UPDATES = {
    'sun-845am': ('8:30 AM', 2),
    'sun-1000am': ('9:30 AM', 3),
    'sun-1130am': ('10:30 AM', 4),
}


def update_sunday_times(apps, schema_editor):
    Gym = apps.get_model('gyms', 'Gym')
    ClassTemplate = apps.get_model('schedule', 'ClassTemplate')
    GymClass = apps.get_model('schedule', 'GymClass')

    pilot_gym = Gym.objects.filter(slug='f45-oak-and-broadway').first()
    if pilot_gym is None:
        return

    for slug, (new_time, row_order) in SUNDAY_TIME_UPDATES.items():
        ClassTemplate.objects.filter(gym=pilot_gym, slug=slug).update(
            time_label=new_time,
            row_order=row_order,
        )

    today = timezone.localdate()
    current_monday = today - timedelta(days=today.weekday())
    upcoming_mondays = [current_monday + timedelta(days=i * 7) for i in range(4)]

    for cls in GymClass.objects.select_related('template').filter(
        gym=pilot_gym,
        week_start__in=upcoming_mondays,
        day_of_week=6,
        template__isnull=False,
    ):
        pair = SUNDAY_TIME_UPDATES.get(cls.template.slug)
        if not pair:
            continue
        cls.time_label = pair[0]
        cls.row_order = pair[1]
        cls.save(update_fields=['time_label', 'row_order', 'updated_at'])


def reverse_noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('schedule', '0008_update_f45_coaches_schedule'),
    ]

    operations = [
        migrations.RunPython(update_sunday_times, reverse_noop),
    ]
