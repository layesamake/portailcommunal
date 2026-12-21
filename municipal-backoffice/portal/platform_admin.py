import hmac
import dns.resolver
from django import forms
from django.contrib import admin, messages
from django.utils.html import format_html
from django_otp.admin import OTPAdminSite, OTPAdminAuthenticationForm
from .models import Municipality, MunicipalityDomain, StaffProfile, AuditEvent
from .rich_text import RichTextFormField, RichTextWidget
from .navigation import ensure_default_navigation
from .admin import StaffUserAdmin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

class PlatformLoginForm(OTPAdminAuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_superuser:
            raise forms.ValidationError("Accès réservé à l’administration centrale.")

class PlatformSite(OTPAdminSite):
    login_form = PlatformLoginForm
    site_header = "Super administration municipale"
    site_title = "Plateforme des communes"
    index_title = "Gestion des communes"
    def has_permission(self, request):
        return super().has_permission(request) and request.user.is_superuser

platform_site = PlatformSite(name="platform_admin")

class NoDeleteAdmin(admin.ModelAdmin):
    def has_delete_permission(self, request, obj=None):
        return False
    def log_change_event(self, request, municipality, action, ref):
        AuditEvent.objects.create(municipality=municipality, actor=request.user, action=action, object_ref=str(ref))


platform_site.register(get_user_model(), StaffUserAdmin)


@admin.register(Group, site=platform_site)
class GroupAdmin(NoDeleteAdmin):
    list_display = ("name", "permission_count")
    search_fields = ("name",)
    filter_horizontal = ("permissions",)
    fieldsets = (("Rôle", {"fields": ("name", "permissions")}),)
    @admin.display(description="Permissions")
    def permission_count(self, obj):
        return obj.permissions.count()

@admin.register(Municipality, site=platform_site)
class MunicipalityAdmin(NoDeleteAdmin):
    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == "description":
            kwargs.update(form_class=RichTextFormField, widget=RichTextWidget)
        return super().formfield_for_dbfield(db_field, request, **kwargs)
    list_display = ("name", "slug", "active")
    search_fields = ("name", "slug")
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if not change:
            ensure_default_navigation(obj)
        self.log_change_event(request, obj, "platform.municipality.update" if change else "platform.municipality.create", obj.pk)

@admin.register(MunicipalityDomain, site=platform_site)
class DomainAdmin(NoDeleteAdmin):
    list_display = ("hostname", "municipality", "verified", "active")
    list_filter = ("verified", "active")
    search_fields = ("hostname", "municipality__name")
    readonly_fields = ("verified", "dns_instructions")
    actions = ("verify_dns",)
    def get_readonly_fields(self, request, obj=None):
        return self.readonly_fields + (("hostname", "municipality") if obj else ())
    @admin.display(description="Preuve DNS TXT")
    def dns_instructions(self, obj):
        if not obj or not obj.pk:
            return "Disponible après création."
        return format_html("Nom : _municipal-verification.{} — Valeur : municipal-verification={}",
            obj.hostname, obj.verification_token)
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        self.log_change_event(request, obj.municipality, "platform.domain.update" if change else "platform.domain.create", obj.pk)
    @admin.action(description="Vérifier la preuve DNS TXT")
    def verify_dns(self, request, queryset):
        for obj in queryset:
            try:
                answers = dns.resolver.resolve("_municipal-verification." + obj.hostname, "TXT", lifetime=5)
                expected = ("municipal-verification=" + obj.verification_token).encode()
                verified = any(hmac.compare_digest(b"".join(answer.strings), expected) for answer in answers)
            except dns.exception.DNSException:
                verified = False
            if not verified:
                self.message_user(request, "Preuve DNS introuvable pour " + obj.hostname, messages.WARNING)
                continue
            obj.verified = True
            obj.save(update_fields=["verified"])
            self.log_change_event(request, obj.municipality, "platform.domain.verify", obj.pk)
            self.message_user(request, "Domaine vérifié : " + obj.hostname, messages.SUCCESS)

@admin.register(StaffProfile, site=platform_site)
class StaffProfileAdmin(NoDeleteAdmin):
    list_display = ("user", "municipality")
    readonly_fields = ("user", "municipality")
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False

@admin.register(AuditEvent, site=platform_site)
class PlatformAuditAdmin(NoDeleteAdmin):
    list_display = ("created_at", "municipality", "actor", "action", "object_ref")
    readonly_fields = ("created_at", "municipality", "actor", "action", "object_ref")
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
