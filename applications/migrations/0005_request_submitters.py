from django.db import migrations


def create_submitters(apps, schema_editor):
    database = schema_editor.connection.alias
    content_types = apps.get_model("contenttypes", "ContentType").objects.using(database)
    permissions = apps.get_model("auth", "Permission").objects.using(database)
    groups = apps.get_model("auth", "Group").objects.using(database)
    users = apps.get_model("users", "User").objects.using(database)

    content_type, _ = content_types.get_or_create(
        app_label="applications", model="request"
    )
    permission, _ = permissions.get_or_create(
        content_type=content_type,
        codename="submit_request",
        defaults={"name": "Может подавать кадровые заявления"},
    )
    group, _ = groups.get_or_create(name="Авторы заявлений")
    group.permissions.add(permission)
    # Existing accounts keep the ability to submit requests after upgrades.
    for user in users.filter(is_active=True).iterator():
        user.groups.add(group)


class Migration(migrations.Migration):
    dependencies = [
        ("applications", "0004_alter_request_options_request_owner"),
        ("users", "0002_user_display_name"),
    ]

    operations = [migrations.RunPython(create_submitters, migrations.RunPython.noop)]
