from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("api", "0004_grupos_e_avaliacoes"),
    ]

    operations = [
        migrations.DeleteModel(
            name="Avaliacao",
        ),
    ]
