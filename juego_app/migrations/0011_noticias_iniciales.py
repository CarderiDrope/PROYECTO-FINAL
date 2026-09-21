"""Deja un par de noticias escritas para que la portada no nazca vacía.

Son de ejemplo: se editan o se borran desde el panel de administración.
"""

from django.db import migrations

NOTICIAS = [
    (
        'Ya puedes elegir capítulo',
        'La sección Capítulos te deja repetir lo que ya jugaste o saltar al '
        'siguiente. Ojo: al repetir un capítulo, tu partida guardada actual '
        'se sustituye por la nueva.',
        True,
    ),
    (
        'Tu progreso viaja con tu cuenta',
        'No tienes que guardar nada a mano. La partida se guarda sola y va '
        'ligada a tu usuario, así que puedes cerrar la pestaña y seguir '
        'desde otro ordenador donde lo dejaste.',
        False,
    ),
]


def crear_noticias(apps, schema_editor):
    Noticia = apps.get_model('juego_app', 'Noticia')
    if Noticia.objects.exists():
        return
    for titulo, cuerpo, destacada in NOTICIAS:
        Noticia.objects.create(titulo=titulo, cuerpo=cuerpo,
                               destacada=destacada, publicada=True)


def borrar_noticias(apps, schema_editor):
    Noticia = apps.get_model('juego_app', 'Noticia')
    Noticia.objects.filter(
        titulo__in=[titulo for titulo, _, _ in NOTICIAS]
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('juego_app', '0010_noticia'),
    ]

    operations = [
        migrations.RunPython(crear_noticias, borrar_noticias),
    ]
