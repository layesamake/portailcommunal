from django.core.exceptions import ValidationError
from django.db import models
from urllib.parse import urlparse
from .models import Content


class RecordDetails(models.Model):
    content = models.OneToOneField(Content, on_delete=models.PROTECT, primary_key=True,
        related_name="%(class)s")
    class Meta:
        abstract = True

    def __str__(self):
        return self.content.title

    def check_scope(self, related):
        if related and self.content_id and related.content.municipality_id != self.content.municipality_id:
            raise ValidationError("La relation doit appartenir à la même commune.")


class ServiceDetails(RecordDetails):
    mission = models.TextField("Missions", blank=True)
    documents = models.TextField("Prestations et documents", blank=True, help_text="Une ligne par élément.")


class DirectoryDetails(RecordDetails):
    role = models.CharField("Fonction", max_length=200, blank=True)
    service = models.ForeignKey(ServiceDetails, verbose_name="Service", null=True, blank=True, on_delete=models.PROTECT)
    def clean(self):
        super().clean()
        self.check_scope(self.service if self.service_id else None)


class ProcedureDetails(RecordDetails):
    class PiecesStatus(models.TextChoices):
        REQUIRED = "necessaires", "Pièces nécessaires"
        NONE = "aucune", "Aucune pièce nécessaire"
        UNKNOWN = "a_verifier", "À vérifier"
    class DepositMode(models.TextChoices):
        PHYSICAL = "physique", "Dépôt physique"
        ONLINE = "en_ligne", "En ligne"
        MIXED = "mixte", "En ligne et dépôt physique"
        UNKNOWN = "a_verifier", "À vérifier"
    class CostType(models.TextChoices):
        FREE = "gratuit", "Gratuit"
        FIXED = "fixe", "Montant fixe"
        VARIABLE = "variable", "Tarif variable"
        UNKNOWN = "a_verifier", "À vérifier"
    class DelayType(models.TextChoices):
        KNOWN = "connu", "Délai connu"
        IMMEDIATE = "immediat", "Délivrance immédiate"
        VARIABLE = "variable", "Délai variable"
        UNKNOWN = "a_verifier", "À vérifier"
    prestation = models.CharField("Prestation ou document", max_length=200, blank=True)
    service = models.ForeignKey(ServiceDetails, verbose_name="Service responsable", null=True, blank=True, on_delete=models.PROTECT)
    beneficiaries = models.TextField("Bénéficiaires et conditions", blank=True)
    pieces_status = models.CharField("Statut des pièces", max_length=40, choices=PiecesStatus.choices, blank=True)
    pieces = models.TextField("Pièces à fournir", blank=True, help_text="Une ligne par pièce.")
    deposit_mode = models.CharField("Mode de dépôt", max_length=40, choices=DepositMode.choices, blank=True)
    deposit_details = models.TextField("Modalités de dépôt", blank=True)
    cost_type = models.CharField("Type de coût", max_length=40, choices=CostType.choices, blank=True)
    cost_amount = models.DecimalField("Montant en FCFA", max_digits=14, decimal_places=2, null=True, blank=True)
    cost_details = models.TextField("Barème ou précision", blank=True)
    delay_type = models.CharField("Type de délai", max_length=40, choices=DelayType.choices, blank=True)
    delay_value = models.CharField("Délai annoncé", max_length=200, blank=True)
    delay_details = models.TextField("Précision du délai", blank=True)
    delivery = models.TextField("Remise du résultat", blank=True)
    def clean(self):
        super().clean()
        self.check_scope(self.service if self.service_id else None)
        if self.cost_amount is not None and self.cost_amount < 0:
            raise ValidationError({"cost_amount": "Le montant doit être positif ou nul."})


class ProjectDetails(RecordDetails):
    status = models.CharField("Statut", max_length=80, blank=True)
    objectives = models.TextField("Objectifs", blank=True)
    start_date = models.DateField("Début", null=True, blank=True)
    end_date = models.DateField("Fin", null=True, blank=True)
    funding = models.TextField("Financement", blank=True)
    budget = models.DecimalField("Budget total en FCFA", max_digits=18, decimal_places=2, null=True, blank=True)
    owner = models.CharField("Maître d’ouvrage", max_length=200, blank=True)
    progress = models.TextField("Étapes et avancement", blank=True)
    reference = models.URLField("Document de référence", max_length=500, blank=True)


class SessionDetails(RecordDetails):
    session_type = models.CharField("Type de session", max_length=80, blank=True)
    date = models.DateField("Date", null=True, blank=True)
    time = models.TimeField("Heure", null=True, blank=True)
    location = models.CharField("Lieu", max_length=200, blank=True)
    agenda = models.TextField("Ordre du jour", blank=True)
    status = models.CharField("Statut", max_length=80, blank=True)
    documents = models.JSONField("Documents de session", default=list, blank=True)
    def clean(self):
        super().clean()
        if not isinstance(self.documents, list) or any(not isinstance(doc, dict) for doc in self.documents):
            raise ValidationError({"documents": "Utilisez une liste d’objets décrivant les documents."})


class DocumentDetails(RecordDetails):
    category = models.CharField("Catégorie", max_length=100, blank=True)
    reference = models.CharField("Référence", max_length=150, blank=True)
    date = models.DateField("Date", null=True, blank=True)
    file_url = models.URLField("Lien du document", max_length=500, blank=True)


class ProcurementDetails(RecordDetails):
    reference = models.CharField("Référence", max_length=150, blank=True)
    status = models.CharField("Statut", max_length=80, blank=True)
    amount = models.DecimalField("Montant en FCFA", max_digits=18, decimal_places=2, null=True, blank=True)
    deadline = models.DateField("Date limite", null=True, blank=True)
    file_url = models.URLField("Lien du document", max_length=500, blank=True)


class AlertDetails(RecordDetails):
    priority = models.CharField("Priorité", max_length=40, blank=True)
    status = models.CharField("Statut", max_length=40, blank=True)
    instructions = models.TextField("Consignes", blank=True)
    start = models.DateTimeField("Début", null=True, blank=True)
    end = models.DateTimeField("Fin", null=True, blank=True)
    source = models.CharField("Source", max_length=200, blank=True)
    issuing_service = models.CharField("Service émetteur", max_length=200, blank=True)


class EventDetails(RecordDetails):
    start = models.DateTimeField("Début", null=True, blank=True)
    end = models.DateTimeField("Fin", null=True, blank=True)
    location = models.CharField("Lieu", max_length=200, blank=True)


class NewsDetails(RecordDetails):
    date = models.DateField("Date de l’actualité", null=True, blank=True)
    service = models.CharField("Service auteur", max_length=200, blank=True)
    location = models.CharField("Lieu", max_length=200, blank=True)
    source = models.URLField("Source externe", max_length=500, blank=True)


DETAIL_MODELS = {
    "service": ServiceDetails, "procedure": ProcedureDetails, "official": DirectoryDetails,
    "agent": DirectoryDetails, "commission": DirectoryDetails, "project": ProjectDetails,
    "session": SessionDetails, "document": DocumentDetails, "procurement": ProcurementDetails,
    "alert": AlertDetails, "event": EventDetails, "news": NewsDetails,
}

def public_details(content):
    model = DETAIL_MODELS.get(content.kind)
    if not model:
        return []
    details = model.objects.filter(content=content).first()
    if not details:
        return []
    rows = []
    for field in model._meta.fields:
        if field.name == "content":
            continue
        value = getattr(details, field.name)
        if isinstance(details, SessionDetails) and field.name == "documents":
            value = [{"name": str(doc.get("nom") or "Document"),
                      "category": str(doc.get("categorie") or ""),
                      "url": doc.get("url", "") if urlparse(str(doc.get("url", ""))).scheme == "https" else ""}
                     for doc in (value or []) if isinstance(doc, dict)]
            if value:
                rows.append({"label": str(field.verbose_name), "value": value, "documents": True})
            continue
        if isinstance(value, ServiceDetails):
            related = value.content
            if related.municipality_id != content.municipality_id or related.state != Content.State.PUBLISHED:
                continue
            value = {"title": related.title, "section": related.section, "slug": related.slug}
        elif field.choices and value:
            value = getattr(details, "get_" + field.name + "_display")()
        if value not in (None, "", [], {}):
            rows.append({"label": str(field.verbose_name), "value": value})
    return rows
