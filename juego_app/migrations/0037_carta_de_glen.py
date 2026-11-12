"""El único archivo de la biblioteca: la carta con la que Glen invita a su sobrina.

Los archivos de 0016_entradas_biblioteca_ejemplo eran de relleno y se retiran,
igual que se hizo con los lugares (0032) y los personajes (0035).

La protagonista la lleva encima desde antes de que empiece la historia, así
que se destapa nada más empezar el capítulo 1, con descubrir("carta_glen")
(fases_historia.rpy). El texto se puede retocar desde el admin.
"""

import importlib

from django.db import migrations

CARTA = (
    'carta_glen', 'Carta del tío Glen',
    'Querida sobrina:\n\n'
    'Espero que esta carta te encuentre bien. Hace tiempo que le doy vueltas '
    'a una idea, y creo que ha llegado el momento de proponértela: ven a vivir '
    'conmigo a Celnaria.\n\n'
    'Mi botica, Lavanda y Salvia, necesita unas manos jóvenes, y tú necesitas '
    'a alguien que te enseñe a usar tu don como es debido. Sé que tu madre no '
    'lo verá con buenos ojos, pero la magia es parte de ti, y mereces aprender '
    'a dominarla sin miedo. Algún día, si tú quieres, este negocio será tuyo.\n\n'
    'Si aceptas, te enviaré un carro para que te recoja. No hace falta que '
    'traigas mucho: aquí tendrás una cama, un techo y todo lo que necesites.\n\n'
    'Te espera con los brazos abiertos,\n'
    'tu tío Glen',
    10,
)


def _archivos_de_ejemplo():
    """Los archivos que creó 0016, sacados de esa misma migración."""
    ejemplo = importlib.import_module(
        'juego_app.migrations.0016_entradas_biblioteca_ejemplo')
    return [fila for fila in ejemplo.ENTRADAS if fila[0] == 'archivo']


def poner_carta(apps, schema_editor):
    EntradaBiblioteca = apps.get_model('juego_app', 'EntradaBiblioteca')
    Capitulo = apps.get_model('juego_app', 'Capitulo')

    for _, nombre, _, _, _ in _archivos_de_ejemplo():
        EntradaBiblioteca.objects.filter(
            categoria='archivo', nombre=nombre).delete()

    uno = Capitulo.objects.filter(numero=1).first()
    if uno is None:
        return

    clave, nombre, descripcion, orden = CARTA
    EntradaBiblioteca.objects.update_or_create(
        clave=clave,
        defaults={
            'categoria': 'archivo',
            'nombre': nombre,
            'descripcion': descripcion,
            'capitulo': uno,
            'orden': orden,
            'publicada': True,
        },
    )


def recuperar_archivos_de_ejemplo(apps, schema_editor):
    EntradaBiblioteca = apps.get_model('juego_app', 'EntradaBiblioteca')
    Capitulo = apps.get_model('juego_app', 'Capitulo')

    EntradaBiblioteca.objects.filter(clave=CARTA[0]).delete()

    for categoria, nombre, descripcion, numero, orden in _archivos_de_ejemplo():
        capitulo = Capitulo.objects.filter(numero=numero).first()
        if capitulo is None:
            continue
        EntradaBiblioteca.objects.get_or_create(
            categoria=categoria, nombre=nombre,
            defaults={'descripcion': descripcion, 'capitulo': capitulo,
                      'orden': orden},
        )


class Migration(migrations.Migration):

    dependencies = [
        ('juego_app', '0036_oliver_sin_tilde'),
    ]

    operations = [
        migrations.RunPython(poner_carta, recuperar_archivos_de_ejemplo),
    ]
