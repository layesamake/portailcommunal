from .models import NavigationItem


DEFAULT_NAVIGATION = (
    ("Accueil", "/", False),
    ("La mairie", "/mairie/", False),
    ("Conseil municipal", "/conseil/", False),
    ("Démarches", "/demarches/", False),
    ("Projets", "/projets/", False),
    ("Transparence", "/transparence/", False),
    ("Publications", "/publications/", False),
    ("⌕ Rechercher", "/recherche/", False),
    ("Contact", "/contact/", False),
    ("Participer", "/participer/", True),
)


def ensure_default_navigation(municipality):
    if NavigationItem.objects.filter(municipality=municipality).exists():
        return
    NavigationItem.objects.bulk_create([
        NavigationItem(municipality=municipality, label=label, path=path,
                       position=(index + 1) * 10, prominent=prominent)
        for index, (label, path, prominent) in enumerate(DEFAULT_NAVIGATION)
    ])
