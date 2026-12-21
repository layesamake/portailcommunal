import json
from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlparse

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify
from portal.models import AuditEvent, Content, KIND_SECTION, Municipality
from portal.record_models import (
    AlertDetails, DirectoryDetails, DocumentDetails, EventDetails, NewsDetails,
    ProcedureDetails, ProcurementDetails, ProjectDetails, ServiceDetails, SessionDetails,
)


def text(value):
    if isinstance(value, dict):
        return str(value.get("label") or value.get("name") or value.get("title") or value.get("value") or "")
    if isinstance(value, list):
        return "\n".join(text(x) for x in value if x)
    return str(value) if value is not None else ""

def code(value):
    return str(value.get("value") or "") if isinstance(value, dict) else text(value)


def number(value):
    try:
        result = Decimal(str(value))
        return result if result.is_finite() and result >= 0 else None
    except (InvalidOperation, ValueError):
        return None


def day(value):
    try:
        return date.fromisoformat(str(value)[:10]) if value else None
    except ValueError:
        return None


def instant(value):
    try:
        result = datetime.fromisoformat(str(value)) if value else None
        return timezone.make_aware(result) if result and timezone.is_naive(result) else result
    except ValueError:
        return None


def web_url(value):
    value = text(value)
    parsed = urlparse(value)
    return value[:500] if parsed.scheme in ("https", "http") and parsed.hostname else ""


class Command(BaseCommand):
    help = "Importe les fiches publiques de référence en brouillons, sans écraser les fiches existantes."

    def add_arguments(self, parser):
        parser.add_argument("author", help="Identifiant du super administrateur responsable de l’import")
        parser.add_argument("--apply", action="store_true", help="Enregistrer les brouillons")

    def handle(self, *args, **options):
        author = get_user_model().objects.filter(username=options["author"], is_active=True, is_superuser=True).first()
        municipality = Municipality.objects.filter(slug="kafountine").first()
        if not author or not municipality:
            raise CommandError("Super administrateur actif ou commune introuvable.")
        path = Path(__file__).resolve().parents[2] / "data" / "kafountine_reference.json"
        rows = json.loads(path.read_text(encoding="utf-8"))
        for row in rows:
            if (row["kind"] not in KIND_SECTION or row["section"] != KIND_SECTION[row["kind"]]
                or urlparse(row["source"]).hostname != "cms.communekafountine.com"
                or len(row["key"]) > 80 or not row["title"]):
                raise CommandError("Fiche source invalide.")
        created = skipped = 0
        services = {}
        with transaction.atomic():
            Municipality.objects.select_for_update().get(pk=municipality.pk)
            for service in ServiceDetails.objects.filter(content__municipality=municipality):
                services[service.content.source_key] = service
            for row in sorted(rows, key=lambda r: r["kind"] != "service"):
                if Content.objects.filter(municipality=municipality, source_key=row["key"]).exists():
                    skipped += 1
                    continue
                if not options["apply"]:
                    created += 1
                    continue
                kind, d = row["kind"], row["details"]
                slug = (kind + "-" + slugify(row["slug"]))[:170].rstrip("-")
                original = slug
                suffix = 1
                while Content.objects.filter(municipality=municipality, section=row["section"], slug=slug).exists():
                    suffix += 1
                    slug = f"{original}-{suffix}"
                body = row["body"] or row["summary"] or text(d.get("utilite") or d.get("objectifs") or d.get("consignes"))
                item = Content.objects.create(municipality=municipality, author=author, section=row["section"],
                    kind=kind, slug=slug, title=row["title"][:200], body=body[:30000],
                    summary=row["summary"][:400], source_key=row["key"], source_url=row["source"])
                if kind == "service":
                    details = ServiceDetails.objects.create(content=item, mission=text(d.get("utilite")),
                        documents=text(d.get("documents")))
                    services[row["key"]] = details
                elif kind == "procedure":
                    service_id = (d.get("service") or {}).get("id")
                    ProcedureDetails.objects.create(content=item, prestation=text(d.get("prestation"))[:200],
                        service=services.get(f"ck_service:{service_id}"),
                        beneficiaries=text(d.get("beneficiaires_conditions")), pieces_status=code(d.get("pieces_statut"))[:40],
                        pieces=text(d.get("pieces")), deposit_mode=code(d.get("mode_depot"))[:40],
                        deposit_details=text(d.get("modalites_depot")), cost_type=code(d.get("cout_type"))[:40],
                        cost_amount=number(d.get("cout_montant")), cost_details=text(d.get("cout_bareme")),
                        delay_type=code(d.get("delai_type"))[:40], delay_value=text(d.get("delai_valeur"))[:200],
                        delay_details=text(d.get("delai_precision")), delivery=text(d.get("remise")))
                elif kind in ("official", "agent", "commission"):
                    DirectoryDetails.objects.create(content=item)
                elif kind == "project":
                    ProjectDetails.objects.create(content=item, status=text(d.get("statut_projet"))[:80],
                        objectives=text(d.get("objectifs")), start_date=day(d.get("date_demarrage")),
                        end_date=day(d.get("date_fin")), funding=text(d.get("financement")),
                        budget=number(d.get("budget_total")), owner=text(d.get("maitre_ouvrage"))[:200],
                        progress=text(d.get("etapes_avancement")), reference=web_url(d.get("reference_document")))
                elif kind == "session":
                    try:
                        at = time.fromisoformat(str(d.get("heure_session")))
                    except ValueError:
                        at = None
                    SessionDetails.objects.create(content=item, session_type=text(d.get("type_session"))[:80],
                        date=day(d.get("date_session")), time=at, location=text(d.get("lieu_session"))[:200],
                        agenda=text(d.get("ordre_du_jour")), status=text(d.get("statut_session"))[:80],
                        documents=d.get("documents_session") or [])
                elif kind == "alert":
                    AlertDetails.objects.create(content=item, priority=text(d.get("priorite"))[:40],
                        status=text(d.get("statut"))[:40], instructions=text(d.get("consignes")),
                        start=instant(d.get("date_debut")), end=instant(d.get("date_fin")),
                        source=text(d.get("source"))[:200], issuing_service=text(d.get("service_emetteur"))[:200])
                elif kind == "news":
                    NewsDetails.objects.create(content=item, date=day(d.get("date_actualite")),
                        service=text(d.get("auteur_service"))[:200], location=text(d.get("lieu"))[:200],
                        source=web_url(d.get("source_externe")))
                elif kind == "document":
                    DocumentDetails.objects.create(content=item)
                elif kind == "procurement":
                    ProcurementDetails.objects.create(content=item)
                elif kind == "event":
                    EventDetails.objects.create(content=item)
                AuditEvent.objects.create(municipality=municipality, actor=author,
                    action="content.import_reference", object_ref=str(item.pk))
                created += 1
        self.stdout.write(f"{'Créés' if options['apply'] else 'À créer'} : {created} ; déjà présents : {skipped}. Aucune publication.")
