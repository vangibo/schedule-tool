from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import CoachProfile


class Command(BaseCommand):
    help = 'Removes all demo coach users except Vanessa, VanTest, and superusers.'

    @transaction.atomic
    def handle(self, *args, **options):
        keep_usernames = {'owner', 'vanessa', 'vantest', 'vanessa.gibeault@gmail.com'}

        # Ensure VanTest exists if not already created
        vantest, created = User.objects.get_or_create(
            username='vantest',
            defaults={'first_name': 'VanTest'},
        )
        if created:
            vantest.set_password('coach123')
            vantest.save()
        CoachProfile.objects.get_or_create(
            user=vantest,
            defaults={'role': CoachProfile.ROLE_COACH, 'color': '#C8102E', 'is_approved': True},
        )

        # Delete all other non-superuser accounts
        removed_qs = User.objects.filter(is_superuser=False).exclude(username__in=keep_usernames)
        removed_count = removed_qs.count()
        removed_qs.delete()

        self.stdout.write(
            self.style.SUCCESS(
                f'Removed {removed_count} extra coach user(s). Remaining users: '
                f'{list(User.objects.values_list("username", flat=True))}'
            )
        )
