from django.contrib.auth.hashers import make_password
from django.db import migrations


def create_bay_fore_gym(apps, schema_editor):
    User = apps.get_model('auth', 'User')
    CoachProfile = apps.get_model('accounts', 'CoachProfile')
    Gym = apps.get_model('gyms', 'Gym')
    GymBranding = apps.get_model('gyms', 'GymBranding')
    GymConfiguration = apps.get_model('gyms', 'GymConfiguration')
    GymLocation = apps.get_model('gyms', 'GymLocation')
    GymSubscription = apps.get_model('gyms', 'GymSubscription')
    GymMembership = apps.get_model('gyms', 'GymMembership')

    gym, _ = Gym.objects.get_or_create(
        slug='bay-fore',
        defaults={
            'name': 'Bay Fore',
            'status': 'active',
            'contact_email': 'murphymiu@gmail.com',
            'country': 'Canada',
            'province_state': 'BC',
            'city': 'Vancouver',
        },
    )

    GymBranding.objects.get_or_create(
        gym=gym,
        defaults={
            'app_title': 'Bay Fore',
            'tagline': 'BAY FORE · COACH COVERAGE',
            'primary_color': '#0f172a',
            'secondary_color': '#1e293b',
            'accent_color': '#2563eb',
        },
    )

    GymConfiguration.objects.get_or_create(
        gym=gym,
        defaults={
            'timezone': 'America/Los_Angeles',
            'location_count': 1,
            'default_coaches_per_class': 2,
            'enable_shift_releases': True,
            'enable_shift_claims': True,
            'require_claim_approval': False,
            'min_release_notice_hours': 6,
            'operating_hours': {'summary': 'Mon–Fri 5:30 AM – 6:30 PM, Sat–Sun 7:30 AM – 11:30 AM'},
            'default_class_categories': [],
        },
    )

    GymLocation.objects.get_or_create(
        gym=gym,
        name='Bay Fore Main Studio',
        defaults={
            'address': 'Vancouver, BC',
            'is_primary': True,
            'is_active': True,
        },
    )

    GymSubscription.objects.get_or_create(
        gym=gym,
        defaults={
            'plan': 'pilot',
            'status': 'active',
            'monthly_price_cents': 0,
        },
    )

    team_specs = [
        {
            'username': 'kevin',
            'first_name': 'Kevin',
            'email': 'murphymiu@gmail.com',
            'password': make_password('kevin123'),
            'profile_role': 'owner',
            'membership_role': 'gym_admin',
            'color': '#0f172a',
        },
        {
            'username': 'jamie',
            'first_name': 'Jamie',
            'email': 'vanessa.gibeaut+bay@gmail.com',
            'password': make_password('coach123'),
            'profile_role': 'coach',
            'membership_role': 'coach',
            'color': '#2563eb',
        },
        {
            'username': 'tony',
            'first_name': 'Tony',
            'email': 'vanessa.gibeaut+bay@gmail.com',
            'password': make_password('coach123'),
            'profile_role': 'coach',
            'membership_role': 'coach',
            'color': '#059669',
        },
    ]

    for spec in team_specs:
        user, created = User.objects.get_or_create(
            username=spec['username'],
            defaults={
                'first_name': spec['first_name'],
                'email': spec['email'],
                'password': spec['password'],
                'is_active': True,
            },
        )
        if not created and not user.email:
            user.email = spec['email']
            user.first_name = spec['first_name']
            user.save(update_fields=['email', 'first_name'])

        CoachProfile.objects.get_or_create(
            user=user,
            defaults={
                'role': spec['profile_role'],
                'color': spec['color'],
                'is_approved': True,
            },
        )

        GymMembership.objects.get_or_create(
            gym=gym,
            user=user,
            defaults={
                'role': spec['membership_role'],
                'status': 'active',
                'coach_color': spec['color'],
            },
        )


def remove_bay_fore_gym(apps, schema_editor):
    Gym = apps.get_model('gyms', 'Gym')
    User = apps.get_model('auth', 'User')
    Gym.objects.filter(slug='bay-fore').delete()
    User.objects.filter(username__in=['kevin', 'jamie', 'tony']).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('gyms', '0002_coachvacation'),
        ('accounts', '0001_initial'),
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.RunPython(create_bay_fore_gym, reverse_code=remove_bay_fore_gym),
    ]
