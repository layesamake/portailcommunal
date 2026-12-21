from django.db import migrations


def enable_unaccent(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute("CREATE EXTENSION IF NOT EXISTS unaccent")


class Migration(migrations.Migration):
    dependencies = [("portal", "0007_mediaasset")]
    operations = [migrations.RunPython(enable_unaccent, migrations.RunPython.noop)]
