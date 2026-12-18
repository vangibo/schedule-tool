from django.db import migrations


def backfill_pilot_gym(apps, schema_editor):
    Gym = apps.get_model('gyms', 'Gym')
    GymBranding = apps.get_model('gyms', 'GymBranding')
    GymConfiguration = apps.get_model('gyms', 'GymConfiguration')
    GymSubscription = apps.get_model('gyms', 'GymSubscription')
    GymMembership = apps.get_model('gyms', 'GymMembership')
    GymLocation = apps.get_model('gyms', 'GymLocation')

    User = apps.get_model('auth', 'User')
    CoachProfile = apps.get_model('accounts', 'CoachProfile')

    ClassTemplate = apps.get_model('schedule', 'ClassTemplate')
    GymClass = apps.get_model('schedule', 'GymClass')
    ScheduleAuditLog = apps.get_model('schedule', 'ScheduleAuditLog')

    pilot_gym, _ = Gym.objects.get_or_create(
        slug='f45-oak-and-broadway',
        defaults={
            'name': 'F45 Oak & Broadway',
            'status': 'active',
            'country': 'Canada',
            'province_state': 'BC',
            'city': 'Vancouver',
        },
    )

    GymBranding.objects.get_or_create(
        gym=pilot_gym,
        defaults={
            'app_title': 'O&B Scheduler',
            'tagline': 'F45 OAK & BROADWAY · COACH COVERAGE',
            'primary_color': '#18125A',
            'secondary_color': '#100b3d',
            'accent_color': '#C8102E',
        },
    )

    GymConfiguration.objects.get_or_create(
        gym=pilot_gym,
        defaults={
            'timezone': 'America/Los_Angeles',
            'location_count': 1,
            'default_coaches_per_class': 2,
            'enable_shift_releases': True,
            'enable_shift_claims': True,
            'require_claim_approval': False,
            'min_release_notice_hours': 0,
            'past_weeks_retention': 4,
            'upcoming_weeks_horizon': 4,
        },
    )

    GymSubscription.objects.get_or_create(
        gym=pilot_gym,
        defaults={
            'plan': 'pilot',
            'status': 'active',
            'monthly_price_cents': 0,
            'billing_notes': 'Pilot gym preserved from single-tenant deployment.',
        },
    )

    GymLocation.objects.get_or_create(
        gym=pilot_gym,
        name='Oak & Broadway Studio',
        defaults={'is_primary': True, 'is_active': True},
    )

    ClassTemplate.objects.filter(gym__isnull=True).update(gym=pilot_gym)
    GymClass.objects.filter(gym__isnull=True).update(gym=pilot_gym)
    ScheduleAuditLog.objects.filter(gym__isnull=True).update(gym=pilot_gym)

    profiles_by_user_id = {p.user_id: p for p in CoachProfile.objects.all()}
    for user in User.objects.exclude(username__in=['kevin', 'jamie', 'tony']):
        profile = profiles_by_user_id.get(user.id)
        if profile is None and not user.is_superuser:
            continue

        is_owner = user.is_superuser or (profile is not None and profile.role == 'owner')
        role = 'gym_admin' if is_owner else 'coach'
        is_approved = is_owner or (profile is not None and profile.is_approved)
        status = 'active' if is_approved else 'invited'

        GymMembership.objects.get_or_create(
            gym=pilot_gym,
            user=user,
            defaults={
                'role': role,
                'status': status,
                'is_primary_admin': (user.username == 'owner'),
                'coach_color': profile.color if profile else '#18125A',
                'phone_number': profile.phone_number if profile else '',
            },
        )


def reverse_noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0004_coachprofile_phone_number'),
        ('gyms', '0001_initial'),
        ('schedule', '0002_classtemplate_gym_gymclass_gym_scheduleauditlog_gym_and_more'),
    ]

    operations = [
        migrations.RunPython(backfill_pilot_gym, reverse_noop),
    ]
