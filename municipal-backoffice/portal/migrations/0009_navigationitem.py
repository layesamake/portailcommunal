from django.db import migrations, models
import django.db.models.deletion


def seed_kafountine_navigation(apps, schema_editor):
    Municipality = apps.get_model("portal", "Municipality")
    NavigationItem = apps.get_model("portal", "NavigationItem")
    municipality = Municipality.objects.filter(slug="kafountine").first()
    if not municipality or NavigationItem.objects.filter(municipality=municipality).exists():
        return
    entries = (
        ("Accueil", "/", False), ("La mairie", "/mairie/", False),
        ("Conseil municipal", "/conseil/", False), ("Démarches", "/demarches/", False),
        ("Projets", "/projets/", False), ("Transparence", "/transparence/", False),
        ("Publications", "/publications/", False), ("⌕ Rechercher", "/recherche/", False),
        ("Contact", "/contact/", False), ("Participer", "/participer/", True),
    )
    NavigationItem.objects.bulk_create([
        NavigationItem(municipality=municipality, label=label, path=path,
                       position=(index + 1) * 10, visible=True, prominent=prominent)
        for index, (label, path, prominent) in enumerate(entries)
    ])


class Migration(migrations.Migration):
    dependencies = [("portal", "0008_enable_unaccent")]
    operations = [
        migrations.CreateModel(
            name="NavigationItem",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("label", models.CharField(max_length=60, verbose_name="Libellé")),
                ("path", models.CharField(help_text="Chemin du portail, par exemple /mairie/ ou /recherche/?q=budget.", max_length=255, verbose_name="Destination")),
                ("position", models.PositiveSmallIntegerField(default=100, verbose_name="Ordre")),
                ("visible", models.BooleanField(default=True, verbose_name="Visible")),
                ("prominent", models.BooleanField(default=False, verbose_name="Afficher en bouton")),
                ("municipality", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,
                    related_name="navigation_items", to="portal.municipality", verbose_name="Commune")),
            ],
            options={"verbose_name": "élément de navigation", "verbose_name_plural": "Navigation",
                     "ordering": ("position", "pk")},
        ),
        migrations.RunPython(seed_kafountine_navigation, migrations.RunPython.noop),
    ]
