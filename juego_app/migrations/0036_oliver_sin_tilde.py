"""Oliver, sin tilde, como se llama en el juego (personajes.rpy).

0035 lo dejó escrito "Óliver" en su etapa y en la de Glen. Se corrige en las
dos, tanto en el nombre como dentro de las descripciones.
"""

from django.db import migrations

CLAVES = ('oliver_presentado', 'glen_tiene_ayudante')


def _cambiar(apps, antes, despues):
    EtapaEntrada = apps.get_model('juego_app', 'EtapaEntrada')
    for etapa in EtapaEntrada.objects.filter(clave__in=CLAVES):
        etapa.nombre = etapa.nombre.replace(antes, despues)
        etapa.descripcion = etapa.descripcion.replace(antes, despues)
        etapa.save(update_fields=['nombre', 'descripcion'])


def quitar_tilde(apps, schema_editor):
    _cambiar(apps, 'Óliver', 'Oliver')


def poner_tilde(apps, schema_editor):
    _cambiar(apps, 'Oliver', 'Óliver')


class Migration(migrations.Migration):

    dependencies = [
        ('juego_app', '0035_personajes_de_los_capitulos_1_y_2'),
    ]

    operations = [
        migrations.RunPython(quitar_tilde, poner_tilde),
    ]
