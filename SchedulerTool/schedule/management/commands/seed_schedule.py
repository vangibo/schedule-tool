from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import CoachProfile
from schedule.models import ClassTemplate, GymClass, ScheduleAuditLog
from schedule.services import sync_rolling_window

SEED_ACCOUNTS = [
    ('owner', 'owner123', 'Gym Owner', CoachProfile.ROLE_OWNER, '#18125A', True),
    ('vanessa', 'coach123', 'Vanessa', CoachProfile.ROLE_COACH, '#0d9488', False),
    ('vantest', 'coach123', 'VanTest', CoachProfile.ROLE_COACH, '#C8102E', False),
]

WEEKLY_TEMPLATE = [
    ('mon-530am', 0, 1, '5:30 AM', '', None, None),
    ('tue-530am', 1, 1, '5:30 AM', '', None, None),
    ('wed-530am', 2, 1, '5:30 AM', '', None, None),
    ('thu-530am', 3, 1, '5:30 AM', '', None, None),
    ('fri-530am', 4, 1, '5:30 AM', '', None, None),
    ('sat-730am', 5, 1, '7:30 AM', '', None, None),
    ('sun-730am', 6, 1, '7:30 AM', '', None, None),

    ('mon-630am', 0, 2, '6:30 AM', '', None, None),
    ('tue-630am', 1, 2, '6:30 AM', '', None, None),
    ('wed-630am', 2, 2, '6:30 AM', '', None, None),
    ('thu-630am', 3, 2, '6:30 AM', '', None, None),
    ('fri-630am', 4, 2, '6:30 AM', '', None, None),
    ('sat-845am', 5, 2, '8:45 AM', '', None, None),
    ('sun-845am', 6, 2, '8:45 AM', '', None, None),

    ('mon-730am', 0, 3, '7:30 AM', '', None, None),
    ('tue-730am', 1, 3, '7:30 AM', '', None, None),
    ('wed-730am', 2, 3, '7:30 AM', '', None, None),
    ('thu-730am', 3, 3, '7:30 AM', '', None, None),
    ('fri-730am', 4, 3, '7:30 AM', '', None, None),
    ('sat-1000am', 5, 3, '10:00 AM', '', None, None),
    ('sun-1000am', 6, 3, '10:00 AM', '', None, None),

    ('sun-1130am', 6, 4, '11:30 AM', 'Hyrox 1hr', None, None),

    ('tue-915am', 1, 5, '9:15 AM', '', None, None),
    ('wed-915am', 2, 5, '9:15 AM', '', None, None),
    ('thu-915am', 3, 5, '9:15 AM', '', None, None),
    ('fri-915am', 4, 5, '9:15 AM', '', None, None),
    ('sat-915am', 5, 5, '9:15 AM', 'Hyrox / Open Gym', None, None),

    ('tue-1215pm', 1, 6, '12:15 PM', '', None, None),
    ('wed-1215pm', 2, 6, '12:15 PM', '', None, None),
    ('thu-1215pm', 3, 6, '12:15 PM', '', None, None),
    ('fri-1215pm', 4, 6, '12:15 PM', '', None, None),

    ('tue-430pm', 1, 7, '4:30 PM', '', 'vanessa', None),
    ('wed-430pm', 2, 7, '4:30 PM', '', None, None),
    ('thu-430pm', 3, 7, '4:30 PM', '', None, None),
    ('fri-430pm', 4, 7, '4:30 PM', '', None, None),

    ('tue-530pm', 1, 8, '5:30 PM', '', 'vanessa', None),
    ('wed-530pm', 2, 8, '5:30 PM', 'HYROX', None, None),
    ('thu-530pm', 3, 8, '5:30 PM', '', None, None),
    ('fri-530pm', 4, 8, '5:30 PM', '', None, None),

    ('tue-630pm', 1, 9, '6:30 PM', '', 'vanessa', None),
    ('thu-630pm', 3, 9, '6:30 PM', '', None, None),
]


class Command(BaseCommand):
    help = 'Seeds Owner, Vanessa, and VanTest accounts, weekly class templates, and the rolling 4-week schedule.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Clear existing GymClass instances and regenerate the rolling 4-week schedule.',
        )

    @transaction.atomic
    def handle(self, *args, **options):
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
            users_by_name[username] = user

        for slug, dow, row_order, time_label, class_name, c1, c2 in WEEKLY_TEMPLATE:
            ClassTemplate.objects.update_or_create(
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

        if options['reset']:
            GymClass.objects.all().delete()
            ScheduleAuditLog.objects.create(
                actor=users_by_name['owner'],
                action=ScheduleAuditLog.ACTION_OVERRIDE,
                summary='Reset rolling 4-week schedule to default template.',
            )

        weeks = sync_rolling_window()
        self.stdout.write(
            self.style.SUCCESS(
                f'Seeded {len(users_by_name)} accounts, {ClassTemplate.objects.count()} templates, '
                f'and {GymClass.objects.count()} classes across {len(weeks)} rolling weeks.'
            )
        )
