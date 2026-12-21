import getpass
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.auth.password_validation import validate_password
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django_otp.plugins.otp_totp.models import TOTPDevice
from portal.models import Municipality, StaffProfile, AuditEvent

ROLES = {
    "Administrateur communal": ["view_content", "add_content", "change_content", "review_content",
        "publish_content", "view_citizencase", "change_citizencase", "view_navigationitem",
        "add_navigationitem", "change_navigationitem", "view_mediaasset", "add_mediaasset"],
    "Rédacteur": ["view_content", "add_content", "change_content", "review_content"],
    "Validateur": ["view_content", "publish_content"],
    "Agent de dossiers": ["view_citizencase", "change_citizencase"],
    "Auditeur": ["view_auditevent", "view_content"],
    "Gestionnaire de navigation": ["view_navigationitem", "add_navigationitem", "change_navigationitem"],
}

class Command(BaseCommand):
    help = "Crée un agent nominatif avec un second facteur TOTP."
    def add_arguments(self, parser):
        parser.add_argument("username")
        parser.add_argument("--municipality", default="kafountine")
        parser.add_argument("--name", default="Commune de Kafountine")
        parser.add_argument("--role", choices=list(ROLES), required=True)
    def handle(self, *args, **options):
        User = get_user_model()
        username = options["username"]
        if User.objects.filter(username=username).exists():
            raise CommandError("Ce compte existe déjà.")
        password = getpass.getpass("Mot de passe de l’agent : ")
        if password != getpass.getpass("Confirmation : "):
            raise CommandError("Les mots de passe diffèrent.")
        user = User(username=username, is_staff=True)
        validate_password(password, user)
        user.set_password(password)
        with transaction.atomic():
            municipality, _ = Municipality.objects.get_or_create(slug=options["municipality"], defaults={"name": options["name"]})
            if not municipality.navigation_items.exists():
                from portal.navigation import ensure_default_navigation
                ensure_default_navigation(municipality)
            user.save()
            StaffProfile.objects.create(user=user, municipality=municipality)
            group, _ = Group.objects.get_or_create(name=options["role"])
            group.permissions.set(Permission.objects.filter(content_type__app_label="portal", codename__in=ROLES[options["role"]]))
            user.groups.add(group)
            device = TOTPDevice.objects.create(user=user, name="Application d’authentification", confirmed=True)
            AuditEvent.objects.create(municipality=municipality, action="staff.enroll", object_ref=str(user.pk))
        self.stdout.write("Scannez cette URI dans une application TOTP sur un terminal privé. Elle contient un secret.")
        self.stdout.write(device.config_url)
