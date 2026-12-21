import uuid
import secrets
from django.conf import settings
from django.core.validators import RegexValidator
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

class Municipality(models.Model):
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=160)
    description = models.TextField(blank=True, max_length=1000)
    primary_color = models.CharField(max_length=7, default="#123C69",
        validators=[RegexValidator(r"^#[0-9a-fA-F]{6}$", "Couleur hexadécimale invalide.")])
    active = models.BooleanField(default=True)
    def __str__(self):
        return self.name

def domain_verification_token():
    return secrets.token_hex(24)

class MunicipalityDomain(models.Model):
    municipality = models.ForeignKey(Municipality, on_delete=models.PROTECT, related_name="domains")
    hostname = models.CharField(max_length=253, unique=True,
        validators=[RegexValidator(r"^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$",
            "Saisissez un nom de domaine complet en minuscules.")])
    verification_token = models.CharField(max_length=48, default=domain_verification_token, editable=False)
    verified = models.BooleanField(default=False, editable=False)
    active = models.BooleanField(default=False)
    def __str__(self):
        return self.hostname
    def clean(self):
        from django.core.exceptions import ValidationError
        super().clean()
        if self.active and not self.verified:
            raise ValidationError("Vérifiez la propriété du domaine avant son activation.")


class NavigationItem(models.Model):
    municipality = models.ForeignKey(Municipality, verbose_name="Commune", on_delete=models.PROTECT,
        related_name="navigation_items")
    label = models.CharField("Libellé", max_length=60)
    path = models.CharField("Destination", max_length=255,
        help_text="Chemin du portail, par exemple /mairie/ ou /recherche/?q=budget.")
    position = models.PositiveSmallIntegerField("Ordre", default=100)
    visible = models.BooleanField("Visible", default=True)
    prominent = models.BooleanField("Afficher en bouton", default=False)

    class Meta:
        verbose_name = "élément de navigation"
        verbose_name_plural = "Navigation"
        ordering = ("position", "pk")

    def __str__(self):
        return self.label

    def clean(self):
        super().clean()
        value = self.path or ""
        path_only = value.split("?", 1)[0].split("#", 1)[0].rstrip("/")
        if (not value.startswith("/") or value.startswith("//") or "\\" in value
                or any(ord(char) < 32 or char.isspace() for char in value)
                or path_only in ("/admin", "/plateforme")
                or path_only.startswith(("/admin/", "/plateforme/"))):
            raise ValidationError({"path": "Saisissez un chemin interne au portail commençant par /, sans espace ni domaine."})

class StaffProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    municipality = models.ForeignKey(Municipality, on_delete=models.PROTECT)

class Section(models.TextChoices):
    MAIRIE = "mairie", "La mairie"
    SERVICES = "services", "Démarches et services"
    PROJETS = "projets", "Projets et réalisations"
    TRANSPARENCE = "transparence", "Transparence"
    VIE = "vie-communale", "Vie communale"
    PARTICIPATION = "participation", "Participation citoyenne"

class ContentKind(models.TextChoices):
    ARTICLE = "article", "Article"
    SERVICE = "service", "Service municipal"
    PROCEDURE = "procedure", "Démarche administrative"
    OFFICIAL = "official", "Élu municipal"
    AGENT = "agent", "Agent municipal"
    COMMISSION = "commission", "Commission"
    SESSION = "session", "Session du conseil"
    PROJECT = "project", "Projet"
    DOCUMENT = "document", "Document public"
    PROCUREMENT = "procurement", "Marché public"
    ALERT = "alert", "Alerte"
    EVENT = "event", "Événement"
    NEWS = "news", "Actualité"

KIND_SECTION = {
    ContentKind.SERVICE: Section.SERVICES, ContentKind.PROCEDURE: Section.SERVICES,
    ContentKind.OFFICIAL: Section.MAIRIE, ContentKind.AGENT: Section.MAIRIE,
    ContentKind.COMMISSION: Section.MAIRIE, ContentKind.SESSION: Section.TRANSPARENCE,
    ContentKind.PROJECT: Section.PROJETS, ContentKind.DOCUMENT: Section.TRANSPARENCE,
    ContentKind.PROCUREMENT: Section.TRANSPARENCE, ContentKind.ALERT: Section.VIE,
    ContentKind.EVENT: Section.VIE, ContentKind.NEWS: Section.VIE,
}

class Content(models.Model):
    class State(models.TextChoices):
        DRAFT = "draft", "Brouillon"
        REVIEW = "review", "En relecture"
        PUBLISHED = "published", "Publié"
        ARCHIVED = "archived", "Archivé"
    municipality = models.ForeignKey(Municipality, verbose_name="Commune", on_delete=models.PROTECT)
    section = models.CharField("Rubrique", max_length=30, choices=Section.choices)
    kind = models.CharField("Type de fiche", max_length=20, choices=ContentKind.choices, default=ContentKind.ARTICLE)
    source_key = models.CharField(max_length=80, blank=True, editable=False)
    source_url = models.URLField(max_length=500, blank=True, editable=False)
    slug = models.SlugField("Adresse courte", max_length=180)
    title = models.CharField("Titre", max_length=200)
    summary = models.CharField("Résumé", max_length=400, blank=True)
    body = models.TextField("Texte", max_length=30000, blank=True)
    state = models.CharField("État", max_length=12, choices=State.choices, default=State.DRAFT)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="Auteur", on_delete=models.PROTECT, related_name="authored_content")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="Validé par", null=True, blank=True, on_delete=models.PROTECT, related_name="approved_content")
    updated_at = models.DateTimeField("Dernière modification", auto_now=True)
    published_at = models.DateTimeField("Date de publication", null=True, blank=True)
    class Meta:
        verbose_name = "contenu"
        verbose_name_plural = "Contenus"
        constraints = [
            models.UniqueConstraint(fields=["municipality", "source_key"], condition=~models.Q(source_key=""), name="unique_municipal_source"),
            models.UniqueConstraint(fields=["municipality", "section", "slug"], condition=models.Q(state="published"), name="unique_published_slug"),
            models.UniqueConstraint(fields=["municipality", "section", "slug"], condition=models.Q(state__in=["draft", "review"]), name="unique_working_slug"),
        ]
        permissions = [("publish_content", "Peut valider et publier"), ("review_content", "Peut soumettre en relecture")]
    def __str__(self):
        return self.title

    def clean(self):
        from django.core.exceptions import ValidationError
        super().clean()
        if self.kind in KIND_SECTION and self.section != KIND_SECTION[self.kind]:
            raise ValidationError({"section": "La rubrique doit correspondre au type de fiche."})
        if self.kind == ContentKind.ARTICLE and not self.body:
            raise ValidationError({"body": "Le texte est requis pour un article."})


class MediaAsset(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    municipality = models.ForeignKey(Municipality, verbose_name="Commune", on_delete=models.PROTECT)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="Ajouté par", on_delete=models.PROTECT)
    original_name = models.CharField("Nom du fichier", max_length=200)
    size = models.PositiveIntegerField("Taille en octets")
    created_at = models.DateTimeField("Date d’ajout", default=timezone.now, editable=False)

    class Meta:
        verbose_name = "image"
        verbose_name_plural = "Images"
        ordering = ("-created_at",)

    def __str__(self):
        return self.original_name

class CitizenCase(models.Model):
    class Kind(models.TextChoices):
        REQUEST = "request", "Demande"
        REPORT = "report", "Signalement"
        PROPOSAL = "proposal", "Proposition"
    class State(models.TextChoices):
        NEW = "new", "Reçu"
        PROCESSING = "processing", "En traitement"
        CLOSED = "closed", "Clôturé"
    reference = models.UUIDField("Référence", default=uuid.uuid4, unique=True, editable=False)
    municipality = models.ForeignKey(Municipality, verbose_name="Commune", on_delete=models.PROTECT)
    citizen = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="Citoyen", on_delete=models.PROTECT)
    kind = models.CharField("Type", max_length=15, choices=Kind.choices)
    subject = models.CharField("Objet", max_length=160)
    description = models.TextField("Description", max_length=4000)
    state = models.CharField("État", max_length=15, choices=State.choices, default=State.NEW)
    response = models.TextField("Réponse", max_length=4000, blank=True)
    created_at = models.DateTimeField("Date de création", default=timezone.now, editable=False)
    updated_at = models.DateTimeField("Dernière modification", auto_now=True)
    class Meta:
        verbose_name = "dossier citoyen"
        verbose_name_plural = "Dossiers citoyens"
    def __str__(self):
        return str(self.reference)

class AuditEvent(models.Model):
    municipality = models.ForeignKey(Municipality, verbose_name="Commune", on_delete=models.PROTECT)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="Agent", null=True, on_delete=models.SET_NULL)
    action = models.CharField("Action", max_length=60)
    object_ref = models.CharField("Référence de l’objet", max_length=100)
    created_at = models.DateTimeField("Date de création", default=timezone.now)
    class Meta:
        verbose_name = "événement d’audit"
        verbose_name_plural = "Journal d’audit"

class RateBucket(models.Model):
    key = models.CharField(max_length=64, primary_key=True)
    count = models.PositiveIntegerField(default=0)
    expires_at = models.DateTimeField(db_index=True)

# Enregistre les fiches spécialisées auprès de Django.
from . import record_models  # noqa: E402,F401
