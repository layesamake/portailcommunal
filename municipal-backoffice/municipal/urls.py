from django.conf import settings
from django.conf.urls.static import static
from django.urls import path
from portal.admin import site
from portal.platform_admin import platform_site
from portal import views
from portal import media

urlpatterns = [
    path("plateforme/", platform_site.urls),
    path("", views.municipal_home, name="municipal-home"),
    path("admin/medias/", media.media_library, name="media-library"),
    path("admin/medias/ajouter/", media.media_upload, name="media-upload"),
    path("publications/medias/<uuid:asset_id>/", media.media_file, name="media-file"),
    path("admin/", site.urls),
    path("api/publications/", views.publications),
    path("publications/", views.publication_list, name="publication-list"),
    path("publications/navigation/", views.navigation_menu, name="navigation-menu"),
    path("publications/rechercher/", views.publication_search, name="publication-search"),
    path("publications/<slug:section>/<slug:slug>/", views.publication_detail, name="publication-detail"),
    path("citoyen/", views.citizen_home, name="citizen-home"),
    path("citoyen/connexion/", views.citizen_login, name="citizen-login"),
    path("citoyen/inscription/", views.citizen_register, name="citizen-register"),
    path("citoyen/activation/", views.citizen_activate, name="citizen-activate"),
    path("citoyen/inscription/renvoi/", views.citizen_resend, name="citizen-resend"),
    path("citoyen/deconnexion/", views.citizen_logout, name="citizen-logout"),
    path("citoyen/dossiers/<uuid:reference>/", views.case_detail, name="case-detail"),
]
if settings.DEBUG:
    from django.contrib.staticfiles.urls import staticfiles_urlpatterns
    urlpatterns += staticfiles_urlpatterns()
