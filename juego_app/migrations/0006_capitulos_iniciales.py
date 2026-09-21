"""Deja creados los capítulos de partida.

Van en una migración y no a mano en el admin para que cualquier copia del
proyecto (o una base de datos recién creada) arranque con la sección de
capítulos ya poblada. El número tiene que coincidir con la etiqueta
"capitulo_N" del guion de Ren'Py.
"""

from django.db import migrations

CAPITULOS = [
    (1, 'El despertar', 'capitulo_1', True),
    (2, 'La biblioteca', 'capitulo_2', True),
    (3, 'Por decidir', 'capitulo_3', False),
]


def crear_capitulos(apps, schema_editor):
    Capitulo = apps.get_model('juego_app', 'Capitulo')
    for numero, titulo, etiqueta, publicado in CAPITULOS:
        Capitulo.objects.get_or_create(
            numero=numero,
            defaults={
                'titulo': titulo,
                'etiqueta_renpy': etiqueta,
                'publicado': publicado,
            },
        )


def borrar_capitulos(apps, schema_editor):
    Capitulo = apps.get_model('juego_app', 'Capitulo')
    Capitulo.objects.filter(
        numero__in=[numero for numero, _, _, _ in CAPITULOS]
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('juego_app', '0005_capitulo_capitulocompletado'),
    ]

    operations = [
        migrations.RunPython(crear_capitulos, borrar_capitulos),
    ]
