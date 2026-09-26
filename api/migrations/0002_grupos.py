from django.apps import apps as global_apps
from django.contrib.auth.management import create_permissions
from django.db import migrations

EQUIPE = [
    "add_profissional",
    "change_profissional",
    "delete_profissional",
    "add_servico",
    "change_servico",
    "delete_servico",
    "add_disponibilidade",
    "change_disponibilidade",
    "delete_disponibilidade",
    "ver_todos_atendidos",
    "ver_todos_agendamentos",
    "confirmar_agendamento",
    "concluir_agendamento",
    "cancelar_agendamento",
]

GRUPOS = {
    "Dono": EQUIPE + ["change_organizacao"],
    "Equipe": EQUIPE,
    "Cliente": [
        "add_atendido",
        "change_atendido",
        "delete_atendido",
        "add_agendamento",
        "cancelar_agendamento",
        "add_avaliacao",
    ],
}


def criar_grupos(apps, schema_editor):
    create_permissions(global_apps.get_app_config("api"), apps=apps, verbosity=0)

    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")

    for nome, codenames in GRUPOS.items():
        grupo, _ = Group.objects.get_or_create(name=nome)
        grupo.permissions.set(
            Permission.objects.filter(content_type__app_label="api", codename__in=codenames)
        )


def remover_grupos(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Group.objects.filter(name__in=GRUPOS).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("api", "0001_initial"),
        ("auth", "0012_alter_user_first_name_max_length"),
        ("contenttypes", "0002_remove_content_type_name"),
    ]

    operations = [
        migrations.RunPython(criar_grupos, remover_grupos),
    ]
