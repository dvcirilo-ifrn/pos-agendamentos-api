from django.db import migrations


def remover_permissoes(apps, schema_editor):
    Permission = apps.get_model("auth", "Permission")
    Permission.objects.filter(content_type__app_label="api", content_type__model="atendido").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("api", "0008_recurso"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="agendamento",
            name="atendido",
        ),
        migrations.DeleteModel(
            name="Atendido",
        ),
        migrations.RunPython(remover_permissoes, migrations.RunPython.noop),
    ]
