from django.db import migrations, models
from django.db.models.functions import Concat

import applications.models


def fill_request_slugs(apps, schema_editor):
    request_model = apps.get_model("applications", "Request")
    request_model.objects.using(schema_editor.connection.alias).update(
        slug=Concat(models.Value("zayavlenie-"), models.F("pk"))
    )


class Migration(migrations.Migration):
    dependencies = [("applications", "0002_add_withdrawn_status")]

    operations = [
        migrations.AddField(
            model_name="request",
            name="slug",
            field=models.SlugField(editable=False, null=True),
        ),
        migrations.RunPython(fill_request_slugs, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="request",
            name="slug",
            field=models.SlugField(
                unique=True,
                editable=False,
                default=applications.models.generate_request_slug,
            ),
        ),
    ]
