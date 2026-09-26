from django.apps import apps as global_apps
from django.contrib.auth.management import create_permissions
from django.db import migrations, models
import django.db.models.deletion


def atualizar_permissoes(apps, schema_editor):
    create_permissions(global_apps.get_app_config("api"), apps=apps, verbosity=0)

    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")

    administrador = Group.objects.filter(name="Administrador").first()
    if administrador:
        administrador.permissions.add(
            *Permission.objects.filter(
                content_type__app_label="api", codename__in=["add_recurso", "change_recurso"]
            )
        )
    Permission.objects.filter(content_type__app_label="api", codename__endswith="_profissional").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("api", "0007_administrador"),
    ]

    operations = [
        migrations.RenameModel("Profissional", "Recurso"),
        migrations.RenameField("agendamento", "profissional", "recurso"),
        migrations.RenameField("disponibilidade", "profissional", "recurso"),
        migrations.RenameField("servico", "profissionais", "recursos"),
        migrations.AlterModelOptions(name="recurso", options={"ordering": ["nome"]}),
        migrations.AlterModelOptions(
            name="disponibilidade",
            options={"ordering": ["recurso", "dia_semana", "hora_inicio"]},
        ),
        migrations.AlterField(
            model_name="recurso",
            name="organizacao",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="recursos",
                to="api.organizacao",
            ),
        ),
        migrations.AlterField(
            model_name="recurso",
            name="foto",
            field=models.ImageField(blank=True, upload_to="recursos/"),
        ),
        migrations.RunPython(atualizar_permissoes, migrations.RunPython.noop),
    ]
