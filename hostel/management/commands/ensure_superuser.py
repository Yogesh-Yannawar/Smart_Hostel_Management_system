"""
Management command: ensure_superuser
Creates a superuser from environment variables if none exists.
Usage: python manage.py ensure_superuser
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from decouple import config


class Command(BaseCommand):
    help = 'Create superuser from env vars if no superuser exists'

    def handle(self, *args, **options):
        User = get_user_model()
        username = config('DJANGO_SUPERUSER_USERNAME', default='admin')
        password = config('DJANGO_SUPERUSER_PASSWORD', default='admin123')
        email = config('DJANGO_SUPERUSER_EMAIL', default='admin@srtmu.ac.in')

        if User.objects.filter(is_superuser=True).exists():
            self.stdout.write(self.style.WARNING('Superuser already exists — skipping.'))
            return

        User.objects.create_superuser(username=username, password=password, email=email)
        self.stdout.write(self.style.SUCCESS(f'Superuser "{username}" created successfully.'))
