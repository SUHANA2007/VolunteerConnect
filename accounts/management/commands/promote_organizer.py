
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.models import User
from accounts.models import UserProfile


class Command(BaseCommand):
    help = "Promote an existing user to Organizer"

    def add_arguments(self, parser):
        parser.add_argument("username", type=str)

    def handle(self, *args, **options):
        username = options["username"]

        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            raise CommandError(f"User '{username}' does not exist.")

        profile, created = UserProfile.objects.get_or_create(user=user)
        profile.role = "ORGANIZER"
        profile.save()

        self.stdout.write(
            self.style.SUCCESS(
                f"{username} is now an ORGANIZER!"
            )
        )
