from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import CoachProfile
from gyms.models import Gym, GymBranding, GymConfiguration, GymMembership, GymSubscription
from gyms.tenancy import PILOT_GYM_SLUG
from schedule.models import ClassTemplate, GymClass, ScheduleAuditLog
from schedule.services import sync_rolling_window

SEED_ACCOUNTS = [
    ('owner', 'owner123', 'Gym Owner', CoachProfile.ROLE_OWNER, '#18125A', True),
    ('vanessa', 'coach123', 'Vanessa', CoachProfile.ROLE_COACH, '#0d9488', False),
    ('vantest', 'coach123', 'VanTest', CoachProfile.ROLE_COACH, '#C8102E', False),
    ('conor', 'coach123', 'Conor', CoachProfile.ROLE_COACH, '#ca8a04', False),
    ('eric', 'coach123', 'Eric', CoachProfile.ROLE_COACH, '#2f6f1b', False),
    ('tai', 'coach123', 'Tai', CoachProfile.ROLE_COACH, '#65a30d', False),
    ('jake', 'coach123', 'Jake', CoachProfile.ROLE_COACH, '#84cc16', False),
    ('julian', 'coach123', 'Julian', CoachProfile.ROLE_COACH, '#c26d5a', False),
    ('jeff', 'coach123', 'Jeff', CoachProfile.ROLE_COACH, '#0891b2', False),
    ('corne', 'coach123', 'Corne', CoachProfile.ROLE_COACH, '#16a34a', False),
    ('roisin', 'coach123', 'Roisin', CoachProfile.ROLE_COACH, '#4f7cac', False),
    ('cleo', 'coach123', 'Cleo', CoachProfile.ROLE_COACH, '#d97706', False),
    ('cj', 'coach123', 'CJ', CoachProfile.ROLE_COACH, '#8b5cf6', False),
]

# Weekly ClassTemplate matching the reference Weekly Schedule image
WEEKLY_TEMPLATE = [
    # Row 1: 5:30 AM (Sat/Sun 7:30 AM)
    ('mon-530am', 0, 1, '5:30 AM', '', 'conor', None),
    ('tue-530am', 1, 1, '5:30 AM', '', 'eric', 'tai'),
    ('wed-530am', 2, 1, '5:30 AM', '', 'conor', None),
    ('thu-530am', 3, 1, '5:30 AM', '', 'julian', 'eric'),
    ('fri-530am', 4, 1, '5:30 AM', '', 'conor', None),
    ('sat-730am', 5, 1, '7:30 AM', '', 'conor', 'cj'),
    ('sun-730am', 6, 1, '7:30 AM', '', 'conor', 'corne'),

    # Row 2: 6:30 AM (Sat 8:45 AM / Sun 8:30 AM)
    ('mon-630am', 0, 2, '6:30 AM', '', 'eric', 'conor'),
    ('tue-630am', 1, 2, '6:30 AM', '', 'eric', 'tai'),
    ('wed-630am', 2, 2, '6:30 AM', '', 'conor', 'jeff'),
    ('thu-630am', 3, 2, '6:30 AM', '', 'julian', 'jake'),
    ('fri-630am', 4, 2, '6:30 AM', '', 'conor', 'jeff'),
    ('sat-845am', 5, 2, '8:45 AM', '', 'conor', 'cj'),
    ('sun-845am', 6, 2, '8:45 AM', '', 'conor', 'corne'),

    # Row 3: 7:30 AM (Sat 10:00 AM / Sun 9:30 AM)
    ('mon-730am', 0, 3, '7:30 AM', '', 'eric', 'conor'),
    ('tue-730am', 1, 3, '7:30 AM', '', 'eric', 'tai'),
    ('wed-730am', 2, 3, '7:30 AM', '', 'conor', 'jeff'),
    ('thu-730am', 3, 3, '7:30 AM', '', 'julian', 'jake'),
    ('fri-730am', 4, 3, '7:30 AM', '', 'conor', 'jeff'),
    ('sat-1000am', 5, 3, '10:00 AM', '', 'conor', 'cj'),
    ('sun-1000am', 6, 3, '10:00 AM', '', 'conor', 'corne'),

    # Row 4: Sun 11:30 AM (Hyrox 1hr)
    ('sun-1130am', 6, 4, '11:30 AM', 'Hyrox 1hr', 'conor', None),

    # Row 5: 9:15 AM (incl. Sat Hyrox / Open Gym)
    ('mon-915am', 0, 5, '9:15 AM', '', 'eric', None),
    ('tue-915am', 1, 5, '9:15 AM', '', 'eric', 'conor'),
    ('wed-915am', 2, 5, '9:15 AM', '', 'conor', None),
    ('thu-915am', 3, 5, '9:15 AM', '', 'jeff', 'jake'),
    ('fri-915am', 4, 5, '9:15 AM', '', 'jeff', None),
    ('sat-915am', 5, 5, '9:15 AM', 'Hyrox / Open Gym', 'conor', None),

    # Row 6: 12:15 PM
    ('mon-1215pm', 0, 6, '12:15 PM', '', 'roisin', None),
    ('tue-1215pm', 1, 6, '12:15 PM', '', 'jeff', 'conor'),
    ('wed-1215pm', 2, 6, '12:15 PM', '', 'conor', None),
    ('thu-1215pm', 3, 6, '12:15 PM', '', 'jeff', 'jake'),
    ('fri-1215pm', 4, 6, '12:15 PM', '', 'roisin', None),

    # Row 7: 4:30 PM
    ('mon-430pm', 0, 7, '4:30 PM', '', 'corne', 'cleo'),
    ('tue-430pm', 1, 7, '4:30 PM', '', 'vanessa', 'cleo'),
    ('wed-430pm', 2, 7, '4:30 PM', '', None, 'roisin'),
    ('thu-430pm', 3, 7, '4:30 PM', '', 'corne', 'cleo'),
    ('fri-430pm', 4, 7, '4:30 PM', '', 'corne', 'cj'),

    # Row 8: 5:30 PM
    ('mon-530pm', 0, 8, '5:30 PM', '', 'corne', 'cleo'),
    ('tue-530pm', 1, 8, '5:30 PM', '', 'vanessa', 'cleo'),
    ('wed-530pm', 2, 8, '5:30 PM', 'Hyrox 1 hr', None, 'roisin'),
    ('thu-530pm', 3, 8, '5:30 PM', '', 'corne', 'cleo'),
    ('fri-530pm', 4, 8, '5:30 PM', '', 'corne', 'cj'),

    # Row 9: 6:30 PM
    ('tue-630pm', 1, 9, '6:30 PM', '', 'vanessa', 'cleo'),
    ('thu-630pm', 3, 9, '6:30 PM', '', 'corne', 'cleo'),
]


class Command(BaseCommand):
    help = 'Seeds coaches, weekly class templates from the reference schedule, and the rolling 4-week schedule.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Clear existing GymClass instances and regenerate the rolling 4-week schedule from templates.',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        pilot_gym, _ = Gym.objects.get_or_create(
            slug=PILOT_GYM_SLUG,
            defaults={
                'name': 'F45 Oak & Broadway',
                'status': Gym.STATUS_ACTIVE,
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
        GymConfiguration.objects.get_or_create(gym=pilot_gym)
        GymSubscription.objects.get_or_create(
            gym=pilot_gym,
            defaults={'plan': GymSubscription.PLAN_PILOT, 'status': GymSubscription.STATUS_ACTIVE},
        )

        users_by_name = {}
        for username, password, first_name, role, color, is_admin in SEED_ACCOUNTS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'first_name': first_name,
                    'is_staff': is_admin,
                    'is_superuser': is_admin,
                },
            )
            if created:
                user.set_password(password)
                user.save()
            CoachProfile.objects.update_or_create(
                user=user,
                defaults={'role': role, 'color': color, 'is_approved': True},
            )
            GymMembership.objects.update_or_create(
                gym=pilot_gym,
                user=user,
                defaults={
                    'role': GymMembership.ROLE_ADMIN if is_admin else GymMembership.ROLE_COACH,
                    'status': GymMembership.STATUS_ACTIVE,
                    'is_primary_admin': (username == 'owner'),
                    'coach_color': color,
                },
            )
            users_by_name[username] = user

        # Link Vanessa's email account if present and no separate 'vanessa' assignments preferred
        active_slugs = set()
        for slug, dow, row_order, time_label, class_name, c1, c2 in WEEKLY_TEMPLATE:
            active_slugs.add(slug)
            ClassTemplate.objects.update_or_create(
                gym=pilot_gym,
                slug=slug,
                defaults={
                    'day_of_week': dow,
                    'row_order': row_order,
                    'time_label': time_label,
                    'class_name': class_name,
                    'default_coach_1': users_by_name.get(c1) if c1 else None,
                    'default_coach_2': users_by_name.get(c2) if c2 else None,
                },
            )

        ClassTemplate.objects.filter(gym=pilot_gym).exclude(slug__in=active_slugs).delete()

        if options['reset']:
            GymClass.objects.filter(gym=pilot_gym).delete()
            ScheduleAuditLog.objects.create(
                gym=pilot_gym,
                actor=users_by_name['owner'],
                action=ScheduleAuditLog.ACTION_OVERRIDE,
                summary='Reset rolling 4-week schedule to updated weekly template.',
            )

        weeks = sync_rolling_window(gym=pilot_gym)
        self.stdout.write(
            self.style.SUCCESS(
                f'Seeded {len(users_by_name)} accounts, {ClassTemplate.objects.filter(gym=pilot_gym).count()} templates, '
                f'and {GymClass.objects.filter(gym=pilot_gym).count()} classes across {len(weeks)} rolling weeks.'
            )
        )
