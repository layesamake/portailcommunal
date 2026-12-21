from django.db import migrations

def seed(apps, schema_editor):
    Municipality = apps.get_model("portal", "Municipality")
    Domain = apps.get_model("portal", "MunicipalityDomain")
    municipality, _ = Municipality.objects.get_or_create(slug="kafountine", defaults={"name": "Commune de Kafountine"})
    Domain.objects.get_or_create(hostname="communekafountine.sn",
        defaults={"municipality": municipality, "verified": True, "active": True})

class Migration(migrations.Migration):
    dependencies = [("portal", "0002_municipality_active_municipality_description_and_more")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
