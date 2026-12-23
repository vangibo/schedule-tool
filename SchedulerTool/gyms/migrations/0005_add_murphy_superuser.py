from django.contrib.auth.hashers import make_password
from django.db import migrations


def create_murphy_superuser(apps, schema_editor):
    User = apps.get_model('auth', 'User')
    CoachProfile = apps.get_model('accounts', 'CoachProfile')

    user, created = User.objects.get_or_create(
        username='murphy_admin',
        defaults={
            'first_name': 'Murphy',
            'email': 'murphymiu@gmail.com',
            'password': make_password('murphy123'),
            'is_staff': True,
            'is_superuser': True,
            'is_active': True,
        },
    )
    if not created:
        user.email = 'murphymiu@gmail.com'
        user.is_staff = True
        user.is_superuser = True
        user.is_active = True
        user.save(update_fields=['email', 'is_staff', 'is_superuser', 'is_active'])

    CoachProfile.objects.get_or_create(
        user=user,
        defaults={
            'role': 'owner',
            'color': '#0f172a',
            'is_approved': True,
        },
    )


def remove_murphy_superuser(apps, schema_editor):
    User = apps.get_model('auth', 'User')
    User.objects.filter(username='murphy_admin').delete()


class Migration(migrations.Migration):

    dependencies = [
        ('gyms', '0004_ensure_bay_fore_isolation'),
        ('accounts', '0001_initial'),
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.RunPython(create_murphy_superuser, reverse_code=remove_murphy_superuser),
    ]
