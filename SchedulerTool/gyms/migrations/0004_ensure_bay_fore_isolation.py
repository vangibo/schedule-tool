from django.db import migrations


def remove_bay_fore_users_from_pilot_gym(apps, schema_editor):
    GymMembership = apps.get_model('gyms', 'GymMembership')
    GymMembership.objects.filter(
        gym__slug='f45-oak-and-broadway',
        user__username__in=['kevin', 'jamie', 'tony'],
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('gyms', '0003_add_bay_fore_gym'),
        ('schedule', '0003_backfill_pilot_gym'),
    ]

    operations = [
        migrations.RunPython(remove_bay_fore_users_from_pilot_gym, reverse_code=migrations.RunPython.noop),
    ]
