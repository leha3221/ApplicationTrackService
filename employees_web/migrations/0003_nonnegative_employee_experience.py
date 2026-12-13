from django.db import migrations, models
from django.db.models.functions import Greatest


class Migration(migrations.Migration):
    dependencies = [("employees_web", "0002_employee_experience")]

    operations = [
        migrations.RemoveField(model_name="employee", name="experience"),
        migrations.AddField(
            model_name="employee",
            name="experience",
            field=models.GeneratedField(
                expression=Greatest(models.F("age") - 20, models.Value(0)),
                output_field=models.IntegerField(),
                db_persist=True,
                verbose_name="Стаж (лет)",
            ),
        ),
    ]
