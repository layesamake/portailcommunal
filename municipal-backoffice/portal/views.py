from django import forms
from django.conf import settings
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm, SetPasswordForm
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.core.mail import send_mail
from urllib.parse import urlencode
from django.urls import reverse
from .security import limited
from django.http import JsonResponse, HttpResponseForbidden
from django.utils.html import strip_tags
from django.db import IntegrityError
from django.db import connection
from django.db.models import Q, Count
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_safe, require_http_methods, require_POST
import unicodedata
from .models import Municipality, Content, CitizenCase, AuditEvent, NavigationItem, Section
from .record_models import public_details
from .rich_text import rich_api_value

@require_GET
def publications(request):
    rows = Content.objects.filter(municipality=request.municipality, state=Content.State.PUBLISHED).order_by("-published_at")
    data = []
    for item in rows:
        body = rich_api_value(item.body)
        details = [{**detail, **rich_api_value(detail["value"])} for detail in public_details(item)]
        data.append({"section": item.section, "kind": item.kind, "slug": item.slug, "title": item.title,
             "summary": item.summary, "body": body["value"], "body_html": body.get("html"),
             "published_at": item.published_at, "details": details})
    response = JsonResponse({"publications": data})
    response["Cache-Control"] = "public, max-age=60"
    return response


@require_safe
def navigation_menu(request):
    rows = NavigationItem.objects.filter(municipality=request.municipality)
    configured = rows.exists()
    items = [{"label": item.label, "path": item.path, "prominent": item.prominent}
             for item in rows.filter(visible=True).order_by("position", "pk")]
    return JsonResponse({"configured": configured, "items": items})

def normalized_search(value):
    return "".join(char for char in unicodedata.normalize("NFKD", value.casefold())
                   if not unicodedata.combining(char))


def filter_publications(rows, query):
    if not query:
        return rows
    if connection.vendor == "postgresql":
        return rows.filter(Q(title__unaccent__icontains=query) |
                           Q(summary__unaccent__icontains=query) |
                           Q(body__unaccent__icontains=query))
    needle = normalized_search(query)
    ids = [item.pk for item in rows.only("pk", "title", "summary", "body").iterator()
           if needle in normalized_search(" ".join((item.title, item.summary, item.body)))]
    return rows.filter(pk__in=ids)


@require_safe
def publication_search(request):
    query = request.GET.get("q", "").strip()[:100]
    if not query:
        return JsonResponse({"results": [], "total": 0})
    rows = Content.objects.filter(municipality=request.municipality, state=Content.State.PUBLISHED)
    rows = filter_publications(rows, query)
    total = rows.count()
    results = []
    for item in rows.order_by("-published_at", "-pk")[:50]:
        excerpt = strip_tags(item.summary or item.body).replace("\u00a0", " ").strip()[:220]
        results.append({"title": item.title, "excerpt": excerpt,
                        "type": "Publication municipale", "section": item.get_section_display(),
                        "href": reverse("publication-detail", args=[item.section, item.slug])})
    response = JsonResponse({"results": results, "total": total})
    response["Cache-Control"] = "public, max-age=60"
    return response


@require_safe
def publication_list(request):
    rows = Content.objects.filter(municipality=request.municipality, state=Content.State.PUBLISHED)
    counts = {entry["section"]: entry["total"] for entry in rows.values("section").annotate(total=Count("pk"))}
    section = request.GET.get("rubrique", "")
    if section not in Section.values:
        section = ""
    query = request.GET.get("q", "").strip()[:100]
    if section:
        rows = rows.filter(section=section)
    rows = filter_publications(rows, query)
    page = Paginator(rows.order_by("-published_at", "-pk"), 12).get_page(request.GET.get("page"))
    params = {"rubrique": section, "q": query}
    previous_url = "?" + urlencode({**params, "page": page.previous_page_number()}) if page.has_previous() else ""
    next_url = "?" + urlencode({**params, "page": page.next_page_number()}) if page.has_next() else ""
    sections = [{"key": key, "label": label, "count": counts.get(key, 0), "active": section == key}
                for key, label in Section.choices]
    return render(request, "portal/publications.html", {"sections": sections, "selected_section": section,
        "query": query, "page": page, "previous_url": previous_url, "next_url": next_url,
        "total": sum(counts.values()), "municipality": request.municipality})

@require_safe
def publication_detail(request, section, slug):
    item = get_object_or_404(Content, municipality=request.municipality,
        section=section, slug=slug, state=Content.State.PUBLISHED)
    return render(request, "portal/publication.html", {"item": item, "details": public_details(item),
        "municipality": request.municipality})

@require_GET
def municipal_home(request):
    if not request.municipality:
        return HttpResponseForbidden()
    return render(request, "portal/municipal_home.html", {"municipality": request.municipality, "sections": Section.choices})

class CitizenLoginForm(AuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if user.is_staff or user.is_superuser:
            raise forms.ValidationError("Utilisez l’administration pour votre compte agent.")

class CitizenRegistrationForm(forms.Form):
    username = forms.CharField(max_length=150, validators=[UnicodeUsernameValidator()])
    email = forms.EmailField(required=True)
    def clean_username(self):
        username = self.cleaned_data["username"]
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("Ce nom de compte est indisponible.")
        return username

class ResendForm(forms.Form):
    email = forms.EmailField()

def send_activation(user, request):
    token = signing.dumps({"id": user.pk, "email": user.email}, salt="citizen-activation")
    link = request.build_absolute_uri(reverse("citizen-activate")) + "?" + urlencode({"token": token})
    return send_mail("Activation de votre compte municipal",
        "Confirmez votre adresse en ouvrant ce lien :\n" + link,
        settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=True)

class CaseForm(forms.ModelForm):
    class Meta:
        model = CitizenCase
        fields = ("kind", "subject", "description")

@require_http_methods(["GET", "POST"])
def citizen_login(request):
    form = CitizenLoginForm(request, data=request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        return redirect("citizen-home")
    return render(request, "portal/form.html", {"form": form, "title": "Connexion citoyenne"})

@require_http_methods(["GET", "POST"])
def citizen_register(request):
    if not settings.CITIZEN_REGISTRATION_ENABLED:
        return HttpResponseForbidden("Les inscriptions citoyennes ne sont pas encore ouvertes.")
    form = CitizenRegistrationForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"]
        if limited("register-email:" + email.casefold(), 3, 3600):
            return HttpResponseForbidden("Veuillez réessayer plus tard.")
        user = User(username=form.cleaned_data["username"], email=email, is_active=False)
        user.set_unusable_password()
        try:
            user.save()
        except IntegrityError:
            form.add_error("username", "Ce nom de compte est indisponible.")
            return render(request, "portal/form.html", {"form": form, "title": "Créer un compte citoyen"})
        send_activation(user, request)
        return render(request, "portal/message.html", {"title": "Vérifiez votre messagerie", "message": "Un lien de confirmation vous a été envoyé si le service de messagerie est disponible."})
    return render(request, "portal/form.html", {"form": form, "title": "Créer un compte citoyen"})

@require_http_methods(["GET", "POST"])
def citizen_resend(request):
    if not settings.CITIZEN_REGISTRATION_ENABLED:
        return HttpResponseForbidden("Les inscriptions citoyennes ne sont pas encore ouvertes.")
    form = ResendForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"]
        if not limited("resend-email:" + email.casefold(), 3, 3600):
            for user in User.objects.filter(email__iexact=email, is_active=False, is_staff=False, is_superuser=False)[:3]:
                send_activation(user, request)
        return render(request, "portal/message.html", {"title": "Demande reçue", "message": "Si un compte est en attente, un lien lui sera envoyé."})
    return render(request, "portal/form.html", {"form": form, "title": "Renvoyer le lien d’activation"})

@require_http_methods(["GET", "POST"])
def citizen_activate(request):
    token = request.POST.get("token", "") if request.method == "POST" else request.GET.get("token", "")
    try:
        data = signing.loads(token, salt="citizen-activation", max_age=86400)
        user = User.objects.get(pk=data["id"], email=data["email"], is_active=False, is_staff=False, is_superuser=False)
    except (signing.BadSignature, User.DoesNotExist, KeyError, TypeError, ValueError):
        return render(request, "portal/message.html", {"title": "Lien invalide", "message": "Ce lien a expiré ou a déjà été utilisé."}, status=400)
    form = SetPasswordForm(user, request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        user.is_active = True
        updated = User.objects.filter(pk=user.pk, is_active=False, is_staff=False, is_superuser=False).update(
            password=user.password, is_active=True)
        if not updated:
            return HttpResponseForbidden("Lien déjà utilisé.")
        return redirect("citizen-login")
    return render(request, "portal/activate.html", {"token": token, "form": form})

@require_POST
def citizen_logout(request):
    logout(request)
    return redirect("citizen-login")

@login_required
@require_http_methods(["GET", "POST"])
def citizen_home(request):
    if request.user.is_staff or request.user.is_superuser:
        return HttpResponseForbidden()
    municipality = request.municipality
    if not municipality:
        return HttpResponseForbidden()
    form = CaseForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        case = form.save(commit=False)
        case.municipality = municipality
        case.citizen = request.user
        case.save()
        AuditEvent.objects.create(municipality=municipality, actor=request.user, action="case.create", object_ref=str(case.reference))
        return redirect("case-detail", reference=case.reference)
    cases = CitizenCase.objects.filter(municipality=municipality, citizen=request.user).order_by("-created_at")
    return render(request, "portal/home.html", {"form": form, "cases": cases})

@login_required
@require_GET
def case_detail(request, reference):
    case = get_object_or_404(CitizenCase, reference=reference, citizen=request.user, municipality=request.municipality)
    return render(request, "portal/case.html", {"case": case})
