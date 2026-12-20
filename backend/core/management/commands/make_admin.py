"""Give an existing account the Admin role: python manage.py make_admin teacher@school.edu

Admins can upload, edit and delete notes and past papers. The sign-up page only creates students,
so this is how a new admin is made (sign up first, then run this)."""
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError

from core.models import Profile


class Command(BaseCommand):
    help = 'Give an existing account (by email) the Admin role.'

    def add_arguments(self, parser):
        parser.add_argument('email')

    def handle(self, *args, email, **options):
        user = User.objects.filter(username__iexact=email).first()
        if user is None:
            raise CommandError(f'No account with the email {email}. Sign up on the website first.')
        profile, _ = Profile.objects.get_or_create(user=user, defaults={'role': 'Admin'})
        profile.role = 'Admin'
        profile.class_name = ''
        profile.save()
        self.stdout.write(self.style.SUCCESS(f'{email} is now an admin. They must log in again.'))
