import getpass
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django_otp.plugins.otp_totp.models import TOTPDevice

class Command(BaseCommand):
    help = "Crée un super administrateur nominatif avec un second facteur TOTP."
    def add_arguments(self, parser):
        parser.add_argument("username")
        parser.add_argument("email")
        modes = parser.add_mutually_exclusive_group()
        modes.add_argument("--reserve", action="store_true")
        modes.add_argument("--activate-reserved", action="store_true")
    def handle(self, *args, **options):
        User = get_user_model()
        existing = User.objects.filter(username=options["username"]).first()
        if options["reserve"]:
            if existing:
                raise CommandError("Ce compte existe déjà.")
            user = User(username=options["username"], email=options["email"], is_active=False)
            user.set_unusable_password()
            user.save()
            self.stdout.write("Compte réservé et désactivé. Activez-le avec --activate-reserved sur un terminal privé.")
            return
        if options["activate_reserved"]:
            if (not existing or existing.email != options["email"] or existing.is_active or existing.is_staff
                or existing.is_superuser or existing.has_usable_password()
                or existing.groups.exists() or existing.user_permissions.exists()):
                raise CommandError("Compte réservé introuvable ou état incompatible.")
            user = existing
            user.is_active = True
            user.is_staff = True
            user.is_superuser = True
        else:
            if existing:
                raise CommandError("Ce compte existe déjà. Aucun droit n’a été modifié.")
            user = User(username=options["username"], email=options["email"], is_staff=True, is_superuser=True)
        password = getpass.getpass("Mot de passe du super administrateur : ")
        if password != getpass.getpass("Confirmation : "):
            raise CommandError("Les mots de passe diffèrent.")
        validate_password(password, user)
        user.set_password(password)
        with transaction.atomic():
            user.save()
            device = TOTPDevice.objects.create(user=user, name="Application d’authentification", confirmed=True)
        self.stdout.write("Scannez cette URI TOTP dans un terminal privé. Ne la partagez pas.")
        self.stdout.write(device.config_url)
