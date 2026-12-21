from django.contrib import admin, messages
from django import forms
from django.db import transaction, IntegrityError
from django.http import HttpResponseForbidden
from django.utils import timezone
from django.urls import reverse
from urllib.parse import urlencode
from django_otp.admin import OTPAdminSite
from .models import Municipality, StaffProfile, Content, CitizenCase, AuditEvent, Section, ContentKind, KIND_SECTION
from .record_models import DETAIL_MODELS, ServiceDetails

class MunicipalAdminSite(OTPAdminSite):
    index_template = "admin/municipal_index.html"

    def index(self, request, extra_context=None):
        context = dict(extra_context or {})
        content_admin = self._registry[Content]
        can_view = content_admin.has_view_or_change_permission(request)
        can_add = content_admin.has_add_permission(request)
        context["municipal_sections"] = section_links(can_view, can_add)
        return super().index(request, context)

def section_links(can_view, can_add):
    listing = reverse("municipal_admin:portal_content_changelist")
    adding = reverse("municipal_admin:portal_content_add")
    return [{"label": label,
             "list_url": listing + "?" + urlencode({"section__exact": value}) if can_view else "",
             "add_url": adding + "?" + urlencode({"section": value}) if can_add else "",
             "types": [{"label": ContentKind(kind).label,
                        "list_url": listing + "?" + urlencode({"kind__exact": kind}) if can_view else "",
                        "add_url": adding + "?" + urlencode({"section": value, "kind": kind}) if can_add else ""}
                       for kind, section in KIND_SECTION.items() if section == value]}
            for value, label in Section.choices] if can_view or can_add else []

site = MunicipalAdminSite(name="municipal_admin")
site.site_header = "Administration municipale"
site.site_title = "Portail municipal"
site.index_title = "Gestion du portail"

def municipality_id(user):
    return StaffProfile.objects.filter(user=user).values_list("municipality_id", flat=True).first()

def record(user, municipality_id, action, reference):
    AuditEvent.objects.create(actor=user, municipality_id=municipality_id, action=action, object_ref=str(reference))

class ScopedAdmin(admin.ModelAdmin):
    field_labels = {
        "municipality": "Commune", "section": "Rubrique", "slug": "Adresse courte",
        "title": "Titre", "summary": "Résumé", "body": "Texte", "state": "État",
        "author": "Auteur", "approved_by": "Validé par", "published_at": "Date de publication",
        "updated_at": "Dernière modification", "created_at": "Date de création", "reference": "Référence",
        "citizen": "Citoyen", "kind": "Type", "subject": "Objet", "description": "Description",
        "response": "Réponse", "actor": "Agent", "action": "Action", "object_ref": "Référence de l’objet",
    }
    def formfield_for_dbfield(self, db_field, request, **kwargs):
        field = super().formfield_for_dbfield(db_field, request, **kwargs)
        if field and db_field.name in self.field_labels:
            field.label = self.field_labels[db_field.name]
        return field
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(municipality_id=municipality_id(request.user))
    def has_add_permission(self, request):
        return bool((request.user.is_superuser or municipality_id(request.user)) and super().has_add_permission(request))
    def has_delete_permission(self, request, obj=None):
        return False
    def get_exclude(self, request, obj=None):
        return () if request.user.is_superuser else ("municipality",)

class DetailsInline(admin.StackedInline):
    extra = 1
    min_num = 1
    max_num = 1
    validate_min = True
    can_delete = False
    def has_add_permission(self, request, obj=None):
        return request.user.has_perm("portal.change_content" if obj else "portal.add_content")
    def has_change_permission(self, request, obj=None):
        return request.user.has_perm("portal.change_content")
    def has_view_permission(self, request, obj=None):
        return request.user.has_perm("portal.view_content") or request.user.has_perm("portal.change_content")
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "service":
            object_id = getattr(request.resolver_match, "kwargs", {}).get("object_id")
            scope = Content.objects.filter(pk=object_id).values_list("municipality_id", flat=True).first() if object_id else None
            if not scope and request.method == "POST" and request.user.is_superuser:
                scope = request.POST.get("municipality") or None
            if not scope and request.user.is_superuser:
                scope = request.GET.get("municipality") or None
                if not scope:
                    ids = list(Municipality.objects.filter(active=True).values_list("pk", flat=True)[:2])
                    scope = ids[0] if len(ids) == 1 else None
            if not scope and not request.user.is_superuser:
                scope = municipality_id(request.user)
            kwargs["queryset"] = ServiceDetails.objects.filter(content__municipality_id=scope) if scope else ServiceDetails.objects.none()
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

DETAIL_INLINES = {
    model: type(model.__name__ + "Inline", (DetailsInline,), {"model": model})
    for model in set(DETAIL_MODELS.values())
}

@admin.register(Content, site=site)
class ContentAdmin(ScopedAdmin):
    change_list_template = "admin/municipal_content_list.html"
    list_display = ("title", "kind", "section", "state", "updated_at")
    list_filter = ("section", "kind", "state")
    search_fields = ("title", "slug")
    readonly_fields = ("state", "author", "approved_by", "published_at", "updated_at", "source_key", "source_url")
    actions = ("submit_review", "return_draft", "publish", "archive", "new_revision")
    def get_readonly_fields(self, request, obj=None):
        return self.readonly_fields + ("kind",) if obj else tuple(
            name for name in self.readonly_fields if name not in ("source_key", "source_url"))
    def get_changeform_initial_data(self, request):
        initial = super().get_changeform_initial_data(request)
        if request.user.is_superuser and not initial.get("municipality"):
            ids = list(Municipality.objects.filter(active=True).values_list("pk", flat=True)[:2])
            if len(ids) == 1:
                initial["municipality"] = ids[0]
        return initial
    def get_inlines(self, request, obj=None):
        kind = obj.kind if obj else (request.POST.get("kind") if request.method == "POST" else request.GET.get("kind"))
        model = DETAIL_MODELS.get(kind)
        return [DETAIL_INLINES[model]] if model else []
    def changelist_view(self, request, extra_context=None):
        context = dict(extra_context or {})
        context["municipal_sections"] = section_links(self.has_view_or_change_permission(request), self.has_add_permission(request))
        return super().changelist_view(request, context)
    def get_form(self, request, obj=None, **kwargs):
        base = super().get_form(request, obj, **kwargs)
        scope = municipality_id(request.user) if not request.user.is_superuser else None
        class ScopedContentForm(base):
            def clean(self):
                data = super().clean()
                municipality = scope or getattr(data.get("municipality"), "pk", None)
                section, slug = data.get("section"), data.get("slug")
                if municipality and section and slug and self.instance._state.adding:
                    if Content.objects.filter(municipality_id=municipality, section=section, slug=slug,
                        state__in=[Content.State.DRAFT, Content.State.REVIEW]).exists():
                        self.add_error("slug", "Une version de travail existe déjà.")
                return data
        return ScopedContentForm
    def has_change_permission(self, request, obj=None):
        if obj and obj.state != Content.State.DRAFT:
            return False
        return super().has_change_permission(request, obj)
    def save_model(self, request, obj, form, change):
        if not change:
            obj.author = request.user
            obj.state = Content.State.DRAFT
            if not request.user.is_superuser:
                obj.municipality_id = municipality_id(request.user)
        super().save_model(request, obj, form, change)
        record(request.user, obj.municipality_id, "content.update" if change else "content.create", obj.pk)
    @admin.action(description="Soumettre les brouillons en relecture", permissions=["change"])
    def submit_review(self, request, queryset):
        if not request.user.has_perm("portal.review_content"):
            self.message_user(request, "Permission de relecture requise.", messages.ERROR)
            return
        for obj in queryset.filter(state=Content.State.DRAFT):
            with transaction.atomic():
                changed = Content.objects.filter(pk=obj.pk, state=Content.State.DRAFT).update(state=Content.State.REVIEW, updated_at=timezone.now())
                if changed:
                    record(request.user, obj.municipality_id, "content.review", obj.pk)
    @admin.action(description="Renvoyer en brouillon", permissions=["view"])
    def return_draft(self, request, queryset):
        if not request.user.has_perm("portal.publish_content"):
            self.message_user(request, "Permission de publication requise.", messages.ERROR)
            return
        for obj in queryset.filter(state=Content.State.REVIEW):
            with transaction.atomic():
                if Content.objects.filter(pk=obj.pk, state=Content.State.REVIEW).update(state=Content.State.DRAFT, updated_at=timezone.now()):
                    record(request.user, obj.municipality_id, "content.return", obj.pk)
    @admin.action(description="Retirer de la publication", permissions=["view"])
    def archive(self, request, queryset):
        if not request.user.has_perm("portal.publish_content"):
            self.message_user(request, "Permission de publication requise.", messages.ERROR)
            return
        for obj in queryset.filter(state=Content.State.PUBLISHED):
            with transaction.atomic():
                Municipality.objects.select_for_update().get(pk=obj.municipality_id)
                if Content.objects.filter(pk=obj.pk, state=Content.State.PUBLISHED).update(state=Content.State.ARCHIVED, updated_at=timezone.now()):
                    record(request.user, obj.municipality_id, "content.archive", obj.pk)
    @admin.action(description="Valider et publier", permissions=["view"])
    def publish(self, request, queryset):
        if not request.user.has_perm("portal.publish_content"):
            self.message_user(request, "Permission de publication requise.", messages.ERROR)
            return
        for candidate in queryset:
            with transaction.atomic():
                Municipality.objects.select_for_update().get(pk=candidate.municipality_id)
                obj = Content.objects.select_for_update().get(pk=candidate.pk)
                if obj.state != Content.State.REVIEW or obj.author_id == request.user.pk:
                    self.message_user(request, "Une publication exige une relecture par un autre agent.", messages.WARNING)
                    continue
                Content.objects.filter(municipality_id=obj.municipality_id, section=obj.section, slug=obj.slug, state=Content.State.PUBLISHED).update(state=Content.State.ARCHIVED)
                obj.state = Content.State.PUBLISHED
                obj.approved_by = request.user
                obj.published_at = timezone.now()
                obj.save(update_fields=["state", "approved_by", "published_at", "updated_at"])
                record(request.user, obj.municipality_id, "content.publish", obj.pk)
    @admin.action(description="Créer une nouvelle version", permissions=["add"])
    def new_revision(self, request, queryset):
        for obj in queryset.filter(state=Content.State.PUBLISHED):
            try:
                with transaction.atomic():
                    rev = Content.objects.create(municipality=obj.municipality, section=obj.section, kind=obj.kind, slug=obj.slug,
                        title=obj.title, summary=obj.summary, body=obj.body, author=request.user)
                    model = DETAIL_MODELS.get(obj.kind)
                    if model:
                        details = model.objects.filter(content=obj).first()
                        if details:
                            values = {f.attname: getattr(details, f.attname) for f in model._meta.fields if f.name != "content"}
                            model.objects.create(content=rev, **values)
                    record(request.user, obj.municipality_id, "content.revision", rev.pk)
            except IntegrityError:
                self.message_user(request, "Une version de travail existe déjà.", messages.WARNING)

@admin.register(CitizenCase, site=site)
class CaseAdmin(ScopedAdmin):
    list_display = ("reference", "kind", "state", "created_at")
    list_filter = ("kind", "state")
    readonly_fields = ("reference", "municipality", "citizen", "kind", "subject", "description", "created_at", "updated_at")
    def has_add_permission(self, request):
        return False
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        record(request.user, obj.municipality_id, "case.update", obj.reference)

@admin.register(AuditEvent, site=site)
class AuditAdmin(ScopedAdmin):
    list_display = ("created_at", "action", "object_ref", "actor")
    readonly_fields = ("municipality", "actor", "action", "object_ref", "created_at")
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
