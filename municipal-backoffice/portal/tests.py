from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission, Group
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from django_otp import DEVICE_ID_SESSION_KEY
from django_otp.plugins.otp_totp.models import TOTPDevice
from django_otp.oath import TOTP
from django.core import signing
from django.core.management import call_command
from django.core.exceptions import ValidationError
from io import StringIO
from io import BytesIO
from tempfile import TemporaryDirectory
from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from .models import Municipality, MunicipalityDomain, StaffProfile, Content, CitizenCase, AuditEvent, MediaAsset, NavigationItem
from .record_models import ServiceDetails, ProcedureDetails
from .rich_text import RichTextFormField, RICH_MARKER, display_rich

class MunicipalSecurityTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.a, _ = Municipality.objects.get_or_create(slug="kafountine", defaults={"name": "Kafountine"})
        self.b = Municipality.objects.create(slug="autre", name="Autre")
        self.editor = User.objects.create_user("redacteur", password="LongPassword!234", is_staff=True)
        self.validator = User.objects.create_user("validateur", password="LongPassword!234", is_staff=True)
        StaffProfile.objects.create(user=self.editor, municipality=self.a)
        StaffProfile.objects.create(user=self.validator, municipality=self.a)
        self.editor.user_permissions.set(Permission.objects.filter(content_type__app_label="portal",
            codename__in=["view_content", "add_content", "change_content", "review_content"]))
        self.validator.user_permissions.set(Permission.objects.filter(content_type__app_label="portal",
            codename__in=["view_content", "publish_content"]))
        self.device = TOTPDevice.objects.create(user=self.validator, confirmed=True)
        self.content = Content.objects.create(municipality=self.a, section="mairie", slug="mairie",
            title="Mairie", body="<script>alert(1)</script>", author=self.editor, state="review")
        self.other = Content.objects.create(municipality=self.b, section="mairie", slug="secret",
            title="Secret", body="Privé", author=self.editor, state="published", published_at=timezone.now())

    def verified_client(self, user, device):
        client = Client()
        client.force_login(user)
        session = client.session
        session[DEVICE_ID_SESSION_KEY] = device.persistent_id
        session.save()
        return client

    @override_settings(PRODUCTION=False, SECURE_SSL_REDIRECT=False)
    def test_admin_requires_otp(self):
        self.client.force_login(self.validator)
        self.assertEqual(self.client.get("/admin/").status_code, 200)
        administrator, _ = Group.objects.get_or_create(name="Administrateur communal")
        self.validator.groups.add(administrator)
        self.client.logout()
        self.client.force_login(self.validator)
        self.assertEqual(self.client.get("/admin/").status_code, 302)
        client = self.verified_client(self.validator, self.device)
        self.assertEqual(client.get("/admin/").status_code, 200)

    @override_settings(PRODUCTION=False, SECURE_SSL_REDIRECT=False)
    def test_user_management_scopes_agents_and_roles(self):
        permissions = Permission.objects.filter(content_type__app_label="portal",
            codename__in=["view_content", "add_content", "change_content"])
        administrator = Group.objects.create(name="Administrateur communal")
        administrator.permissions.set(permissions)
        self.validator.groups.add(administrator)
        client = self.verified_client(self.validator, self.device)
        response = client.get("/admin/auth/user/")
        self.assertEqual(response.status_code, 200)
        response = client.post("/admin/auth/user/add/", {
            "username": "agent-nouveau", "email": "agent@example.org", "password1": "MotDePasseSolide!234",
            "password2": "MotDePasseSolide!234", "is_active": "on", "is_staff": "on",
            "municipality": self.a.pk, "groups": [administrator.pk]})
        self.assertEqual(response.status_code, 302)
        agent = get_user_model().objects.get(username="agent-nouveau")
        self.assertEqual(StaffProfile.objects.get(user=agent).municipality_id, self.a.pk)
        self.assertTrue(agent.groups.filter(name="Administrateur communal").exists())
        self.assertContains(client.get("/admin/auth/user/"), "agent-nouveau")
        self.assertNotContains(client.get("/admin/auth/user/"), "autre")

    def test_french_section_dashboard(self):
        client = self.verified_client(self.editor, TOTPDevice.objects.create(user=self.editor, confirmed=True))
        response = client.get("/admin/")
        for label in ["La mairie", "Démarches et services", "Projets et réalisations", "Transparence", "Vie communale", "Participation citoyenne"]:
            self.assertContains(response, label)
        response = client.get("/admin/portal/content/add/?section=services")
        self.assertEqual(response.context["adminform"].form.initial["section"], "services")
        response = client.get("/admin/portal/content/?section__exact=services")
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Mairie</a>", html=False)

    @override_settings(PRODUCTION=False, SECURE_SSL_REDIRECT=False)
    def test_navigation_admin_is_scoped_and_validates_destinations(self):
        self.assertEqual(NavigationItem.objects.filter(municipality=self.a).count(), 10)
        other = NavigationItem.objects.create(municipality=self.b, label="Autre commune",
            path="/autre/", position=5)
        permissions = Permission.objects.filter(content_type__app_label="portal",
            codename__in=["view_navigationitem", "add_navigationitem", "change_navigationitem"])
        self.editor.user_permissions.add(*permissions)
        client = self.verified_client(self.editor, TOTPDevice.objects.create(user=self.editor, confirmed=True))
        dashboard = client.get("/admin/")
        self.assertContains(dashboard, "Gérer le menu")
        listing = client.get("/admin/portal/navigationitem/")
        self.assertEqual(listing.status_code, 200)
        self.assertNotContains(listing, "Autre commune")
        response = client.post("/admin/portal/navigationitem/add/", {
            "municipality": self.b.pk, "label": "Bibliothèque", "path": "/bibliotheque/",
            "position": 55, "visible": "on"})
        self.assertEqual(response.status_code, 302)
        item = NavigationItem.objects.get(label="Bibliothèque")
        self.assertEqual(item.municipality_id, self.a.pk)
        self.assertNotEqual(client.get(f"/admin/portal/navigationitem/{other.pk}/change/").status_code, 200)
        self.assertEqual(client.post("/admin/portal/navigationitem/add/", {
            "label": "Lien dangereux", "path": "//exemple.org/", "position": 60,
            "visible": "on"}).status_code, 200)
        self.assertFalse(NavigationItem.objects.filter(label="Lien dangereux").exists())
        self.assertTrue(AuditEvent.objects.filter(action="navigation.create", object_ref=str(item.pk)).exists())

    @override_settings(ALLOWED_HOSTS=["*"], PRODUCTION=False, SECURE_SSL_REDIRECT=False)
    def test_navigation_feed_is_public_and_tenant_scoped(self):
        MunicipalityDomain.objects.create(municipality=self.b, hostname="ville.example.org", verified=True, active=True)
        NavigationItem.objects.create(municipality=self.b, label="Accueil autre", path="/", position=10)
        NavigationItem.objects.create(municipality=self.b, label="Caché", path="/cache/", position=20, visible=False)
        local = self.client.get("/publications/navigation/").json()
        self.assertTrue(local["configured"])
        self.assertIn("Accueil", [item["label"] for item in local["items"]])
        self.assertNotIn("Accueil autre", [item["label"] for item in local["items"]])
        other = self.client.get("/publications/navigation/", HTTP_HOST="ville.example.org").json()
        self.assertEqual([item["label"] for item in other["items"]], ["Accueil autre"])
        self.assertEqual(self.client.head("/publications/navigation/").status_code, 200)

    def test_dashboard_counts_navigation_and_rich_editor(self):
        device = TOTPDevice.objects.create(user=self.editor, confirmed=True)
        client = self.verified_client(self.editor, device)
        response = client.get("/admin/")
        self.assertContains(response, "Tableau de bord")
        self.assertContains(response, "portal/icons/landmark.svg")
        self.assertEqual(response.context["municipal_metrics"][1]["count"], 1)
        self.assertNotContains(response, "Dossiers à traiter")
        response = client.get("/admin/portal/content/add/?section=services&kind=procedure")
        self.assertContains(response, "portal/editor/quill.js")
        self.assertContains(response, "municipal-rich-input")
        self.assertContains(response, "Pièces à fournir")

    def test_rich_text_preserves_formatting_and_rejects_active_content(self):
        raw = RICH_MARKER + '<p><strong>Bonjour</strong> <a href="https://example.org">Lien</a></p>' \
            '<img src="https://example.org/image.jpg" onerror="alert(1)" alt="Test">' \
            '<iframe src="https://www.youtube-nocookie.com/embed/abcdefghijk"></iframe>' \
            '<iframe src="https://example.org/evil"></iframe><script>alert(1)</script><a href="javascript:alert(1)">X</a>'
        result = RichTextFormField().clean(raw)
        output = str(display_rich(result))
        for safe in ("<strong>Bonjour</strong>", "https://example.org/image.jpg", "youtube-nocookie.com/embed/abcdefghijk"):
            self.assertIn(safe, output)
        for unsafe in ("onerror", "example.org/evil", "<script", "javascript:"):
            self.assertNotIn(unsafe, output)
        self.assertIn("&lt;script&gt;", str(display_rich("<script>legacy</script>")))

    @override_settings(ALLOWED_HOSTS=["*"])
    def test_media_upload_is_scoped_and_only_published_images_are_public(self):
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            editor_device = TOTPDevice.objects.create(user=self.editor, confirmed=True)
            client = self.verified_client(self.editor, editor_device)
            output = BytesIO()
            Image.new("RGB", (32, 24), "red").save(output, format="PNG")
            original = output.getvalue()
            response = client.post("/admin/medias/ajouter/", {
                "municipality": self.b.pk,
                "image": SimpleUploadedFile("photo.png", original, content_type="image/png")})
            self.assertEqual(response.status_code, 201)
            url = response.json()["url"]
            asset = MediaAsset.objects.get()
            self.assertEqual(asset.municipality_id, self.a.pk)
            preview = client.get(url)
            self.assertEqual(preview.status_code, 200)
            preview.close()
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertEqual(len(client.get("/admin/medias/").json()["images"]), 1)
            self.assertEqual(client.post("/admin/medias/ajouter/", {
                "image": SimpleUploadedFile("bad.svg", b"<svg></svg>", content_type="image/svg+xml")}).status_code, 400)
            self.content.body = RICH_MARKER + f'<p><img src="{url}" alt="Photo"></p>'
            self.content.state = Content.State.PUBLISHED
            self.content.save()
            public = self.client.get(url)
            self.assertEqual(public.status_code, 200)
            public.close()
            self.assertIn(url, str(display_rich(self.content.body)))
            self.assertEqual(self.client.get(url, HTTP_HOST="ville.example.org").status_code, 404)

    def test_media_requires_otp_and_csrf(self):
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            output = BytesIO()
            Image.new("RGB", (8, 8), "blue").save(output, format="PNG")
            file = SimpleUploadedFile("photo.png", output.getvalue(), content_type="image/png")
            self.client.force_login(self.editor)
            self.assertEqual(self.client.post("/admin/medias/ajouter/", {"image": file}).status_code, 403)
            device = TOTPDevice.objects.create(user=self.editor, confirmed=True)
            strict = Client(enforce_csrf_checks=True)
            strict.force_login(self.editor)
            session = strict.session
            session[DEVICE_ID_SESSION_KEY] = device.persistent_id
            session.save()
            self.assertEqual(strict.post("/admin/medias/ajouter/", {
                "image": SimpleUploadedFile("photo.png", output.getvalue(), content_type="image/png")}).status_code, 403)

    def test_reference_import_preserves_relations_and_is_idempotent(self):
        root = get_user_model().objects.create_superuser("principal", "principal@example.org", "LongPassword!234")
        call_command("import_kafountine_reference", root.username, stdout=StringIO())
        self.assertFalse(Content.objects.filter(source_key__startswith="ck_").exists())
        call_command("import_kafountine_reference", root.username, "--apply", stdout=StringIO())
        self.assertEqual(ServiceDetails.objects.count(), 24)
        self.assertEqual(ProcedureDetails.objects.count(), 10)
        self.assertEqual(ProcedureDetails.objects.filter(service__isnull=False).count(), 10)
        self.assertFalse(Content.objects.filter(source_key__startswith="ck_", state="published").exists())
        count = Content.objects.count()
        call_command("import_kafountine_reference", root.username, "--apply", stdout=StringIO())
        self.assertEqual(Content.objects.count(), count)
        item = Content.objects.get(source_key="ck_demarche:764") if Content.objects.filter(source_key="ck_demarche:764").exists() else Content.objects.filter(kind="procedure").first()
        device = TOTPDevice.objects.create(user=root, confirmed=True)
        response = self.verified_client(root, device).get(f"/admin/portal/content/{item.pk}/change/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Pièces à fournir")

    def test_procedure_rejects_cross_municipality_service(self):
        service_content = Content.objects.create(municipality=self.b, section="services", kind="service",
            slug="service", title="Service", author=self.editor)
        service = ServiceDetails.objects.create(content=service_content)
        procedure = Content.objects.create(municipality=self.a, section="services", kind="procedure",
            slug="procedure", title="Démarche", author=self.editor)
        with self.assertRaises(ValidationError):
            ProcedureDetails(content=procedure, service=service).full_clean()

    def test_public_details_do_not_reveal_unpublished_service(self):
        service_content = Content.objects.create(municipality=self.a, section="services", kind="service",
            slug="etat-civil", title="État civil", author=self.editor)
        service = ServiceDetails.objects.create(content=service_content)
        procedure = Content.objects.create(municipality=self.a, section="services", kind="procedure",
            slug="acte", title="Acte", author=self.editor, state="published")
        ProcedureDetails.objects.create(content=procedure, service=service, cost_type="fixe", cost_amount=300)
        details = self.client.get("/api/publications/").json()["publications"][0]["details"]
        self.assertNotIn("Service responsable", [row["label"] for row in details])
        service_content.state = "published"
        service_content.save()
        response = self.client.get("/publications/services/acte/")
        self.assertContains(response, "État civil")

    def test_platform_requires_superuser_and_otp(self):
        client = self.verified_client(self.validator, self.device)
        self.assertEqual(client.get("/plateforme/").status_code, 302)
        root = get_user_model().objects.create_superuser("principal", "principal@example.org", "LongPassword!234")
        device = TOTPDevice.objects.create(user=root, confirmed=True)
        self.assertEqual(self.verified_client(root, device).get("/plateforme/").status_code, 200)
        self.client.force_login(root)
        self.assertEqual(self.client.get("/plateforme/").status_code, 302)

    @override_settings(ALLOWED_HOSTS=["*"])
    def test_verified_domain_isolation(self):
        MunicipalityDomain.objects.create(municipality=self.b, hostname="ville.example.org", verified=True, active=True)
        self.content.state = "published"
        self.content.published_at = timezone.now()
        self.content.save()
        rows = self.client.get("/api/publications/", HTTP_HOST="ville.example.org").json()["publications"]
        self.assertEqual([row["slug"] for row in rows], ["secret"])
        self.assertEqual(self.client.get("/plateforme/", HTTP_HOST="ville.example.org").status_code, 404)
        self.assertEqual(self.client.get("/", HTTP_HOST="unknown.example.org").status_code, 404)
        self.assertEqual(self.client.get("/", HTTP_HOST="ville.example.org").status_code, 200)

    def test_real_otp_login(self):
        token = str(TOTP(self.device.bin_key).token()).zfill(6)
        response = self.client.post("/admin/login/", {"username": "validateur", "password": "LongPassword!234",
            "otp_device": self.device.persistent_id, "otp_token": token})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.get("/admin/").status_code, 200)

    @override_settings(CITIZEN_REGISTRATION_ENABLED=True)
    def test_citizen_activation_requires_password_and_valid_token(self):
        response = self.client.post("/citoyen/inscription/", {"username": "nouveau", "email": "citoyen@example.org"})
        self.assertEqual(response.status_code, 200)
        user = get_user_model().objects.get(username="nouveau")
        self.assertFalse(user.is_active)
        self.assertFalse(user.has_usable_password())
        token = signing.dumps({"id": user.pk, "email": user.email}, salt="citizen-activation")
        self.assertEqual(self.client.post("/citoyen/activation/", {"token": "invalide"}).status_code, 400)
        response = self.client.post("/citoyen/activation/", {"token": token,
            "new_password1": "MotDePasseSolide!345", "new_password2": "MotDePasseSolide!345"})
        self.assertEqual(response.status_code, 302)
        user.refresh_from_db()
        self.assertTrue(user.is_active)
        self.assertEqual(self.client.get("/citoyen/activation/", {"token": token}).status_code, 400)

    def test_public_feed_excludes_drafts_and_other_municipalities(self):
        self.assertEqual(self.client.get("/api/publications/").json()["publications"], [])
        self.content.state = "published"
        self.content.published_at = timezone.now()
        self.content.save()
        rows = self.client.get("/api/publications/").json()["publications"]
        self.assertEqual([r["slug"] for r in rows], ["mairie"])
        self.assertNotIn("author", rows[0])

    @override_settings(PRODUCTION=False, SECURE_SSL_REDIRECT=False)
    def test_publication_register_filters_searches_and_paginates(self):
        for index in range(14):
            Content.objects.create(municipality=self.a, section="services", slug=f"service-{index}",
                title=f"Service municipal {index}", body="Informations pratiques", author=self.editor,
                state=Content.State.PUBLISHED, published_at=timezone.now())
        first = self.client.get("/publications/?rubrique=services")
        self.assertEqual(first.status_code, 200)
        self.assertContains(first, "14 résultats")
        self.assertContains(first, "Page 1 sur 2")
        self.assertContains(first, "Participation citoyenne")
        second = self.client.get("/publications/?rubrique=services&page=2")
        self.assertEqual(second.context["page"].number, 2)
        self.assertEqual(len(second.context["page"].object_list), 2)
        search = self.client.get("/publications/", {"q": "Service municipal 13"})
        self.assertContains(search, "1 résultat")
        self.assertNotContains(search, "Secret")
        accented = Content.objects.create(municipality=self.a, section="services", slug="etat-civil",
            title="État civil", body="Démarches d’état civil", author=self.editor,
            state=Content.State.PUBLISHED, published_at=timezone.now())
        without_accent = self.client.get("/publications/", {"q": "etat civil"})
        self.assertContains(without_accent, accented.title)
        escaped = self.client.get("/publications/", {"q": "<script>alert(1)</script>"})
        self.assertNotContains(escaped, "<script>", html=False)
        empty = self.client.get("/publications/", {"rubrique": "participation"})
        self.assertContains(empty, "Aucune publication trouvée")
        self.assertEqual(self.client.head("/publications/").status_code, 200)

    @override_settings(ALLOWED_HOSTS=["*"], PRODUCTION=False, SECURE_SSL_REDIRECT=False)
    def test_general_search_exposes_only_published_local_content(self):
        MunicipalityDomain.objects.create(municipality=self.b, hostname="ville.example.org", verified=True, active=True)
        self.content.title = "État civil"
        self.content.summary = "Actes et démarches"
        self.content.state = Content.State.PUBLISHED
        self.content.published_at = timezone.now()
        self.content.save()
        self.other.title = "État civil privé"
        self.other.save()
        response = self.client.get("/publications/rechercher/", {"q": "etat civil"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total"], 1)
        self.assertEqual(response.json()["results"][0]["href"], "/publications/mairie/mairie/")
        self.assertNotIn("privé", str(response.json()))
        self.assertEqual(self.client.get("/publications/rechercher/", {"q": ""}).json()["results"], [])
        self.assertEqual(self.client.head("/publications/rechercher/").status_code, 200)
        other = self.client.get("/publications/rechercher/", {"q": "etat civil"}, HTTP_HOST="ville.example.org")
        self.assertEqual(other.json()["total"], 1)
        self.assertEqual(other.json()["results"][0]["title"], "État civil privé")

    def test_admin_scope_and_publication(self):
        client = self.verified_client(self.validator, self.device)
        response = client.get("/admin/portal/content/")
        self.assertNotContains(response, "Secret")
        response = client.post("/admin/portal/content/", {"action": "publish", "_selected_action": [self.content.pk, self.other.pk]})
        self.assertEqual(response.status_code, 302)
        self.content.refresh_from_db()
        self.assertEqual(self.content.state, "published")
        self.assertEqual(self.content.approved_by_id, self.validator.pk)
        self.assertTrue(AuditEvent.objects.filter(action="content.publish").exists())
        self.other.refresh_from_db()
        self.assertEqual(self.other.title, "Secret")

    @override_settings(PRODUCTION=False, SECURE_SSL_REDIRECT=False)
    def test_published_content_can_be_revised_from_the_list(self):
        self.content.state = Content.State.PUBLISHED
        self.content.published_at = timezone.now()
        self.content.save()
        client = self.verified_client(self.editor, TOTPDevice.objects.create(user=self.editor, confirmed=True))
        listing = client.get("/admin/portal/content/")
        self.assertContains(listing, "Modifier un contenu")
        response = client.post("/admin/portal/content/", {
            "action": "new_revision", "_selected_action": [self.content.pk]})
        self.assertEqual(response.status_code, 302)
        draft = Content.objects.get(municipality=self.a, section=self.content.section,
            slug=self.content.slug, state=Content.State.DRAFT)
        self.assertEqual(client.get(f"/admin/portal/content/{draft.pk}/change/").status_code, 200)

    @override_settings(PRODUCTION=False, SECURE_SSL_REDIRECT=False)
    def test_clicking_published_content_opens_an_automatic_editable_revision(self):
        self.content.state = Content.State.PUBLISHED
        self.content.published_at = timezone.now()
        self.content.save()
        client = self.verified_client(self.editor, TOTPDevice.objects.create(user=self.editor, confirmed=True))
        response = client.get(f"/admin/portal/content/{self.content.pk}/change/")
        self.assertEqual(response.status_code, 302)
        draft = Content.objects.get(municipality=self.a, section=self.content.section,
            slug=self.content.slug, state=Content.State.DRAFT)
        self.assertEqual(response.url, f"/admin/portal/content/{draft.pk}/change/")

    def test_author_can_publish_draft_directly_with_publication_permission(self):
        self.content.author = self.validator
        self.content.state = Content.State.DRAFT
        self.content.save()
        client = self.verified_client(self.validator, self.device)
        response = client.post("/admin/portal/content/", {"action": "publish", "_selected_action": [self.content.pk]})
        self.assertEqual(response.status_code, 302)
        self.content.refresh_from_db()
        self.assertEqual(self.content.state, "published")
        self.assertEqual(self.content.approved_by_id, self.validator.pk)
        self.assertTrue(AuditEvent.objects.filter(action="content.publish", object_ref=str(self.content.pk)).exists())

    def test_bulk_publish_drafts_without_review(self):
        second = Content.objects.create(municipality=self.a, section="vie-communale", slug="nouvelle",
            title="Nouvelle", body="Texte", author=self.validator, state=Content.State.DRAFT)
        self.content.state = Content.State.DRAFT
        self.content.save(update_fields=["state"])
        client = self.verified_client(self.validator, self.device)
        response = client.post("/admin/portal/content/", {"action": "publish",
            "_selected_action": [self.content.pk, second.pk]})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Content.objects.filter(pk__in=[self.content.pk, second.pk],
            state=Content.State.PUBLISHED, approved_by=self.validator).count(), 2)

    def test_case_ownership_and_csrf(self):
        User = get_user_model()
        owner = User.objects.create_user("citoyen", password="LongPassword!234")
        stranger = User.objects.create_user("autre", password="LongPassword!234")
        case = CitizenCase.objects.create(municipality=self.a, citizen=owner, kind="report", subject="Voirie", description="Signalement")
        client = Client(enforce_csrf_checks=True)
        client.force_login(stranger)
        self.assertEqual(client.get(f"/citoyen/dossiers/{case.reference}/").status_code, 404)
        self.assertEqual(client.post("/citoyen/", {"subject": "test"}).status_code, 403)
        client.force_login(owner)
        self.assertEqual(client.get(f"/citoyen/dossiers/{case.reference}/").status_code, 200)

    def test_limits_and_headers(self):
        for _ in range(10):
            self.client.post("/citoyen/connexion/", {"username": "inconnu", "password": "invalid"})
        self.assertEqual(self.client.post("/citoyen/connexion/", {"username": "inconnu", "password": "invalid"}).status_code, 429)
        response = self.client.get("/api/publications/")
        self.assertIn("script-src 'self'", response["Content-Security-Policy"])
        self.assertEqual(self.client.post("/citoyen/", data="x" * 65537, content_type="text/plain").status_code, 413)

    def test_search_input_is_escaped(self):
        client = self.verified_client(self.validator, self.device)
        response = client.get("/admin/portal/content/", {"q": "' OR 1=1 --"})
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Secret")
