from django.apps import apps as global_apps
from django.contrib.auth.management import create_permissions
from django.db import migrations

EQUIPE = [
    "add_profissional",
    "change_profissional",
    "add_servico",
    "change_servico",
    "add_disponibilidade",
    "change_disponibilidade",
    "delete_disponibilidade",
    "view_atendido",
    "view_agendamento",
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
        "avaliar_agendamento",
    ],
}


def atualizar(apps, schema_editor):
    create_permissions(global_apps.get_app_config("api"), apps=apps, verbosity=0)

    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    Avaliacao = apps.get_model("api", "Avaliacao")
    Agendamento = apps.get_model("api", "Agendamento")

    for avaliacao in Avaliacao.objects.all():
        Agendamento.objects.filter(id=avaliacao.agendamento_id).update(
            nota=avaliacao.nota, comentario=avaliacao.comentario
        )

    for nome, codenames in GRUPOS.items():
        grupo, _ = Group.objects.get_or_create(name=nome)
        grupo.permissions.set(
            Permission.objects.filter(content_type__app_label="api", codename__in=codenames)
        )

    Permission.objects.filter(
        content_type__app_label="api",
        codename__in=["ver_todos_atendidos", "ver_todos_agendamentos"],
    ).delete()
    Permission.objects.filter(
        content_type__app_label="api", content_type__model="avaliacao"
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("api", "0003_avaliacao_no_agendamento"),
    ]

    operations = [
        migrations.RunPython(atualizar, migrations.RunPython.noop),
    ]
