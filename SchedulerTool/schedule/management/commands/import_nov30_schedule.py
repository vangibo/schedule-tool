from datetime import date
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction

from schedule.models import GymClass

# Schedule extracted from the Weekly Schedule (Mon Nov 30 – Sun Dec 6, 2026).
# Tuple format: (YYYY-MM-DD, time_label, class_name, assign_vanessa_pos1)
NOV30_SCHEDULE = [
    # Mon 30 (2026-11-30)
    (date(2026, 11, 30), '5:30 AM', '', False),
    (date(2026, 11, 30), '6:30 AM', '', False),
    (date(2026, 11, 30), '7:30 AM', '', False),
    (date(2026, 11, 30), '9:15 AM', '', False),
    (date(2026, 11, 30), '12:15 PM', '', False),
    (date(2026, 11, 30), '4:30 PM', '', False),
    (date(2026, 11, 30), '5:30 PM', '', False),

    # Tues 1 (2026-12-01)
    (date(2026, 12, 1), '5:30 AM', '', False),
    (date(2026, 12, 1), '6:30 AM', '', False),
    (date(2026, 12, 1), '7:30 AM', '', False),
    (date(2026, 12, 1), '9:15 AM', '', False),
    (date(2026, 12, 1), '12:15 PM', '', False),
    (date(2026, 12, 1), '4:30 PM', '', True),
    (date(2026, 12, 1), '5:30 PM', '', True),
    (date(2026, 12, 1), '6:30 PM', '', True),

    # Weds 2 (2026-12-02)
    (date(2026, 12, 2), '5:30 AM', '', False),
    (date(2026, 12, 2), '6:30 AM', '', False),
    (date(2026, 12, 2), '7:30 AM', '', False),
    (date(2026, 12, 2), '9:15 AM', '', False),
    (date(2026, 12, 2), '12:15 PM', '', False),
    (date(2026, 12, 2), '4:30 PM', '', False),
    (date(2026, 12, 2), '5:30 PM', 'Hyrox 1 hr', False),

    # Thurs 3 (2026-12-03)
    (date(2026, 12, 3), '5:30 AM', '', False),
    (date(2026, 12, 3), '6:30 AM', '', False),
    (date(2026, 12, 3), '7:30 AM', '', False),
    (date(2026, 12, 3), '9:15 AM', '', False),
    (date(2026, 12, 3), '12:15 PM', '', False),
    (date(2026, 12, 3), '4:30 PM', '', False),
    (date(2026, 12, 3), '5:30 PM', '', False),
    (date(2026, 12, 3), '6:30 PM', '', False),

    # Fri 4 (2026-12-04)
    (date(2026, 12, 4), '5:30 AM', '', False),
    (date(2026, 12, 4), '6:30 AM', '', False),
    (date(2026, 12, 4), '7:30 AM', '', False),
    (date(2026, 12, 4), '9:15 AM', '', False),
    (date(2026, 12, 4), '12:15 PM', '', False),
    (date(2026, 12, 4), '4:30 PM', '', False),
    (date(2026, 12, 4), '5:30 PM', '', False),

    # Sat 5 (2026-12-05)
    (date(2026, 12, 5), '7:30 AM', '', False),
    (date(2026, 12, 5), '8:45 AM', '', False),
    (date(2026, 12, 5), '10:00 AM', '', False),
    (date(2026, 12, 5), '9:15 AM', 'Hyrox / Open Gym', False),

    # Sun 6 (2026-12-06)
    (date(2026, 12, 6), '7:30 AM', '', False),
    (date(2026, 12, 6), '8:45 AM', '', False),
    (date(2026, 12, 6), '10:00 AM', '', False),
    (date(2026, 12, 6), '11:30 AM', 'Hyrox 1hr', False),
]


class Command(BaseCommand):
    help = 'Creates GymClass entries for the Mon Nov 30 - Sun Dec 6 weekly schedule (leaving non-Vanessa coaches vacant).'

    @transaction.atomic
    def handle(self, *args, **options):
        vanessa_user = (
            User.objects.filter(username__iexact='vanessa.gibeault@gmail.com').first()
            or User.objects.filter(username__iexact='vanessa').first()
        )
        if vanessa_user is None:
            self.stdout.write(self.style.WARNING('Vanessa user not found; all coach positions will be vacant.'))

        created_count = 0
        for cls_date, time_label, class_name, assign_vanessa in NOV30_SCHEDULE:
            _, created = GymClass.objects.get_or_create(
                date=cls_date,
                time_label=time_label,
                defaults={
                    'day_of_week': cls_date.weekday(),
                    'class_name': class_name,
                    'coach_1': vanessa_user if assign_vanessa else None,
                    'coach_2': None,
                },
            )
            if created:
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(f'Created {created_count} new GymClass records (total in DB: {GymClass.objects.count()}).')
        )
