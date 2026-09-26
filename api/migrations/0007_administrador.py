from django.db import migrations


def criar_administrador(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    User = apps.get_model("api", "User")

    Group.objects.filter(name="Dono").update(name="Administrador")
    administrador = Group.objects.get(name="Administrador")

    equipe = Group.objects.filter(name="Equipe").first()
    if equipe:
        for usuario in User.objects.filter(groups=equipe):
            usuario.groups.add(administrador)
        equipe.delete()


class Migration(migrations.Migration):
    dependencies = [
        ("api", "0006_capacidade"),
    ]

    operations = [
        migrations.RunPython(criar_administrador, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name="profissional",
            name="usuario",
        ),
    ]
