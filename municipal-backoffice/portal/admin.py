from django.contrib import admin, messages
from django import forms
from django.db import transaction, IntegrityError
from django.db.models import Count, TextField
from django.http import HttpResponseForbidden
from django.utils import timezone
from django.urls import reverse
from urllib.parse import urlencode
from django_otp.admin import OTPAdminSite
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import UserCreationForm, AdminPasswordChangeForm
from django.contrib.auth.models import Group
from .auth import MunicipalAuthenticationForm, requires_otp
from .models import Municipality, MunicipalityDomain, StaffProfile, Content, CitizenCase, AuditEvent, NavigationItem, Section, ContentKind, KIND_SECTION
from .record_models import DETAIL_MODELS, ServiceDetails
from .rich_text import RichTextFormField, RichTextWidget

class MunicipalAdminSite(OTPAdminSite):
    login_form = MunicipalAuthenticationForm
    index_template = "admin/municipal_index.html"
    site_url = None

    def has_permission(self, request):
        if not super(OTPAdminSite, self).has_permission(request):
            return False
        return not requires_otp(request.user) or request.user.is_verified()

    def each_context(self, request):
        context = super().each_context(request)
        context["municipal_ui"] = True
        if not self.has_permission(request):
            return context
        content_admin = self._registry[Content]
        can_view = content_admin.has_view_or_change_permission(request)
        can_add = content_admin.has_add_permission(request)
        context["municipal_sections"] = section_links(can_view, can_add, request=request)
        navigation_admin = self._registry[NavigationItem]
        context["municipal_navigation_url"] = (reverse("municipal_admin:portal_navigationitem_changelist")
            if navigation_admin.has_view_or_change_permission(request) else "")
        municipalities = Municipality.objects.filter(active=True)
        if not request.user.is_superuser:
            municipalities = municipalities.filter(pk=municipality_id(request.user))
        names = list(municipalities.values_list("name", flat=True)[:2])
        context["municipal_name"] = names[0] if len(names) == 1 else "Administration des communes"
        if len(names) == 1:
            hostname = MunicipalityDomain.objects.filter(municipality__in=municipalities,
                active=True, verified=True).values_list("hostname", flat=True).first()
            if hostname:
                context["site_url"] = "https://" + hostname
        context["municipal_registers"] = [
            model for app in context["available_apps"] for model in app["models"]
            if model["object_name"] not in ("Content", "NavigationItem") and model.get("admin_url")
        ]
        return context

    def index(self, request, extra_context=None):
        context = dict(extra_context or {})
        content_admin = self._registry[Content]
        can_view = content_admin.has_view_or_change_permission(request)
        can_add = content_admin.has_add_permission(request)
        sections = section_links(can_view, can_add, request=request)
        context["municipal_sections"] = sections
        metrics = []
        if can_view:
            queryset = content_admin.get_queryset(request)
            state_counts = {row["state"]: row["count"] for row in queryset.values("state").annotate(count=Count("pk"))}
            section_counts = {row["section"]: row["count"] for row in queryset.values("section").annotate(count=Count("pk"))}
            kind_counts = {row["kind"]: row["count"] for row in queryset.values("kind").annotate(count=Count("pk"))}
            listing = reverse("municipal_admin:portal_content_changelist")
            for label, state, tone in [
                ("Brouillons", Content.State.DRAFT, "draft"),
                ("À relire", Content.State.REVIEW, "review"),
                ("Publiés", Content.State.PUBLISHED, "published"),
            ]:
                metrics.append({"label": label, "count": state_counts.get(state, 0),
                    "url": listing + "?" + urlencode({"state__exact": state}), "tone": tone})
            for section in sections:
                section["count"] = section_counts.get(section["key"], 0)
                for item in section["types"]:
                    item["count"] = kind_counts.get(item["key"], 0)
            context["recent_contents"] = [
                {"title": item.title, "kind": item.get_kind_display(), "state": item.get_state_display(),
                 "state_key": item.state, "date": item.updated_at,
                 "url": reverse("municipal_admin:portal_content_change", args=[item.pk])}
                for item in queryset.order_by("-updated_at", "-pk")[:6]
            ]
            context["content_listing"] = listing
        case_admin = self._registry[CitizenCase]
        if case_admin.has_view_or_change_permission(request):
            metrics.append({"label": "Dossiers à traiter",
                "count": case_admin.get_queryset(request).exclude(state=CitizenCase.State.CLOSED).count(),
                "url": reverse("municipal_admin:portal_citizencase_changelist"), "tone": "cases"})
        context["municipal_metrics"] = metrics
        return super().index(request, context)

def section_links(can_view, can_add, request=None):
    listing = reverse("municipal_admin:portal_content_changelist")
    adding = reverse("municipal_admin:portal_content_add")
    filters = request.GET if request else {}
    current_kind = filters.get("kind__exact") or filters.get("kind")
    current_section = filters.get("section__exact") or filters.get("section") or KIND_SECTION.get(current_kind)
    return [{"label": label, "key": value, "active": current_section == value,
             "list_url": listing + "?" + urlencode({"section__exact": value}) if can_view else "",
             "add_url": adding + "?" + urlencode({"section": value}) if can_add else "",
             "types": [{"label": ContentKind(kind).label, "key": kind, "active": current_kind == kind,
                        "list_url": listing + "?" + urlencode({"kind__exact": kind}) if can_view else "",
                        "add_url": adding + "?" + urlencode({"section": value, "kind": kind}) if can_add else ""}
                       for kind, section in KIND_SECTION.items() if section == value]}
            for value, label in Section.choices] if can_view or can_add else []

site = MunicipalAdminSite(name="municipal_admin")
site.site_header = "Administration municipale"
site.site_title = "Portail municipal"
site.index_title = "Tableau de bord"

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


@admin.register(NavigationItem, site=site)
class NavigationAdmin(ScopedAdmin):
    list_display = ("label", "path", "position", "visible", "prominent")
    list_editable = ("position", "visible", "prominent")
    list_filter = ("visible",)
    search_fields = ("label", "path")
    ordering = ("position", "pk")
    fieldsets = (("Lien du menu", {"fields": ("municipality", "label", "path", "position", "visible", "prominent")}),)

    def get_fieldsets(self, request, obj=None):
        fields = ("municipality", "label", "path", "position", "visible", "prominent")
        if not request.user.is_superuser:
            fields = tuple(field for field in fields if field != "municipality")
        return (("Lien du menu", {"fields": fields}),)

    def get_readonly_fields(self, request, obj=None):
        return ("municipality",) if obj and request.user.is_superuser else ()

    def has_view_permission(self, request, obj=None):
        return (not obj or request.user.is_superuser or obj.municipality_id == municipality_id(request.user)) \
            and super().has_view_permission(request, obj)

    def has_change_permission(self, request, obj=None):
        return (not obj or request.user.is_superuser or obj.municipality_id == municipality_id(request.user)) \
            and super().has_change_permission(request, obj)

    def save_model(self, request, obj, form, change):
        if not request.user.is_superuser:
            obj.municipality_id = municipality_id(request.user)
        super().save_model(request, obj, form, change)
        record(request.user, obj.municipality_id, "navigation.update" if change else "navigation.create", obj.pk)


class StaffUserForm(forms.ModelForm):
    password1 = forms.CharField(label="Mot de passe", widget=forms.PasswordInput, required=False)
    password2 = forms.CharField(label="Confirmation", widget=forms.PasswordInput, required=False)
    municipality = forms.ModelChoiceField(label="Commune", queryset=Municipality.objects.filter(active=True), required=False)
    groups = forms.ModelMultipleChoiceField(label="Rôles et permissions", queryset=Group.objects.all(), required=False)

    class Meta:
        model = get_user_model()
        fields = ("username", "email", "first_name", "last_name", "is_active", "is_staff", "municipality", "groups")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["municipality"].initial = StaffProfile.objects.filter(user=self.instance).values_list("municipality_id", flat=True).first()
            self.fields["groups"].initial = self.instance.groups.all()

    def clean(self):
        data = super().clean()
        if data.get("password1") != data.get("password2"):
            self.add_error("password2", "Les mots de passe diffèrent.")
        if not self.instance.pk and not data.get("password1"):
            self.add_error("password1", "Le mot de passe est requis à la création.")
        return data

    def save(self, commit=True):
        user = super().save(commit=False)
        if self.cleaned_data.get("password1"):
            user.set_password(self.cleaned_data["password1"])
        user.is_superuser = False
        if commit:
            user.save()
            user.groups.set(self.cleaned_data.get("groups", []))
            municipality = self.cleaned_data.get("municipality")
            if municipality:
                StaffProfile.objects.update_or_create(user=user, defaults={"municipality": municipality})
        return user

    def save_m2m(self):
        self.instance.groups.set(self.cleaned_data.get("groups", []))
        municipality = self.cleaned_data.get("municipality")
        if municipality:
            StaffProfile.objects.update_or_create(user=self.instance, defaults={"municipality": municipality})


class StaffUserAdmin(admin.ModelAdmin):
    form = StaffUserForm
    add_form = StaffUserForm
    list_display = ("username", "email", "staff_municipality", "is_active", "role_names")
    list_filter = ("is_active", "groups")
    search_fields = ("username", "email", "first_name", "last_name")
    exclude = ("password", "last_login", "date_joined", "is_superuser", "user_permissions")
    fieldsets = (("Compte", {"fields": ("username", "password1", "password2", "email", "first_name", "last_name", "is_active", "is_staff", "municipality", "groups")}),)
    add_fieldsets = fieldsets
    def staff_municipality(self, obj):
        return StaffProfile.objects.filter(user=obj).values_list("municipality__name", flat=True).first() or "—"
    staff_municipality.short_description = "Commune"
    def role_names(self, obj):
        return ", ".join(obj.groups.values_list("name", flat=True)) or "Aucun rôle"
    role_names.short_description = "Rôles"
    def get_queryset(self, request):
        qs = super().get_queryset(request).filter(is_superuser=False)
        if not request.user.is_superuser:
            qs = qs.filter(staffprofile__municipality_id=municipality_id(request.user))
        return qs
    def has_module_permission(self, request):
        return request.user.is_superuser or requires_otp(request.user)
    def has_add_permission(self, request):
        return self.has_module_permission(request)
    def has_change_permission(self, request, obj=None):
        return self.has_module_permission(request)
    def save_model(self, request, obj, form, change):
        user = form.save()
        if user.pk != obj.pk:
            obj.pk = user.pk
        municipality = StaffProfile.objects.filter(user=user).values_list("municipality_id", flat=True).first()
        if municipality:
            record(request.user, municipality, "staff.update" if change else "staff.create", user.pk)
    def has_delete_permission(self, request, obj=None):
        return False


site.register(get_user_model(), StaffUserAdmin)

class DetailsInline(admin.StackedInline):
    extra = 1
    min_num = 1
    max_num = 1
    validate_min = True
    can_delete = False
    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if isinstance(db_field, TextField):
            kwargs.update(form_class=RichTextFormField, widget=RichTextWidget)
        return super().formfield_for_dbfield(db_field, request, **kwargs)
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
    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if isinstance(db_field, TextField):
            kwargs.update(form_class=RichTextFormField, widget=RichTextWidget)
        return super().formfield_for_dbfield(db_field, request, **kwargs)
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
        sections = section_links(self.has_view_or_change_permission(request), self.has_add_permission(request), request)
        context["municipal_sections"] = sections
        for section in sections:
            if section["active"]:
                current = next((item for item in section["types"] if item["active"]), section)
                context["municipal_list_title"] = current["label"]
                context["municipal_add_url"] = current["add_url"]
                break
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
        if obj and obj.state == Content.State.PUBLISHED:
            return self.has_add_permission(request) and self.get_queryset(request).filter(pk=obj.pk).exists()
        if obj and obj.state != Content.State.DRAFT:
            return False
        return super().has_change_permission(request, obj)

    def _create_revision(self, obj, user):
        existing = Content.objects.filter(municipality=obj.municipality, section=obj.section,
            slug=obj.slug, state=Content.State.DRAFT).first()
        if existing:
            return existing, False
        with transaction.atomic():
            rev = Content.objects.create(municipality=obj.municipality, section=obj.section, kind=obj.kind,
                slug=obj.slug, title=obj.title, summary=obj.summary, body=obj.body, author=user)
            model = DETAIL_MODELS.get(obj.kind)
            if model:
                details = model.objects.filter(content=obj).first()
                if details:
                    values = {f.attname: getattr(details, f.attname) for f in model._meta.fields if f.name != "content"}
                    model.objects.create(content=rev, **values)
            record(user, obj.municipality_id, "content.revision", rev.pk)
        return rev, True

    def change_view(self, request, object_id, form_url="", extra_context=None):
        obj = self.get_queryset(request).filter(pk=object_id).first()
        if obj and obj.state == Content.State.PUBLISHED and self.has_add_permission(request):
            revision, created = self._create_revision(obj, request.user)
            if created:
                self.message_user(request, "Une nouvelle version a été créée. Vous pouvez maintenant la modifier.", messages.SUCCESS)
            return redirect(reverse("municipal_admin:portal_content_change", args=[revision.pk]))
        return super().change_view(request, object_id, form_url, extra_context)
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
        published = 0
        skipped = 0
        for candidate in queryset:
            with transaction.atomic():
                Municipality.objects.select_for_update().get(pk=candidate.municipality_id)
                obj = Content.objects.select_for_update().get(pk=candidate.pk)
                if obj.state not in (Content.State.DRAFT, Content.State.REVIEW):
                    skipped += 1
                    continue
                Content.objects.filter(municipality_id=obj.municipality_id, section=obj.section, slug=obj.slug, state=Content.State.PUBLISHED).update(state=Content.State.ARCHIVED)
                obj.state = Content.State.PUBLISHED
                obj.approved_by = request.user
                obj.published_at = timezone.now()
                obj.save(update_fields=["state", "approved_by", "published_at", "updated_at"])
                record(request.user, obj.municipality_id, "content.publish", obj.pk)
                published += 1
        if published:
            self.message_user(request, f"{published} contenu(s) publié(s).", messages.SUCCESS)
        if skipped:
            self.message_user(request, f"{skipped} contenu(s) déjà publié(s) ou archivé(s) ignoré(s).", messages.WARNING)
    @admin.action(description="Créer une nouvelle version", permissions=["add"])
    def new_revision(self, request, queryset):
        created = 0
        for obj in queryset.filter(state=Content.State.PUBLISHED):
            try:
                _revision, was_created = self._create_revision(obj, request.user)
                created += int(was_created)
            except IntegrityError:
                self.message_user(request, "Une version de travail existe déjà.", messages.WARNING)
        if created:
            self.message_user(request, f"{created} nouvelle(s) version(s) créée(s) en brouillon. Ouvrez le brouillon pour modifier le contenu.", messages.SUCCESS)

@admin.register(CitizenCase, site=site)
class CaseAdmin(ScopedAdmin):
    list_display = ("reference", "kind", "state", "created_at")
    list_filter = ("kind", "state")
    readonly_fields = ("reference", "municipality", "citizen", "kind", "subject", "description", "created_at", "updated_at")
    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == "response":
            kwargs.update(form_class=RichTextFormField, widget=RichTextWidget)
        return super().formfield_for_dbfield(db_field, request, **kwargs)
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
