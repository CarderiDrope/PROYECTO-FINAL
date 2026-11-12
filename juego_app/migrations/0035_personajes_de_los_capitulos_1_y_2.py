"""Los personajes de verdad, en lugar de los de relleno.

Como con los lugares (0032), los personajes de 0016_entradas_biblioteca_ejemplo
eran de ejemplo y se retiran. Entran los tres que aparecen en el capítulo 1:
el cochero, el tío Glen y un chico misterioso que de momento es "???".

Glen y Óliver tienen además una etapa cada uno (EtapaEntrada) que se destapa
en el capítulo 2, cuando Glen presenta a Óliver y explica para qué lo quiere:
la de Glen cambia la frase "Parece que trabaja solo" por la de su ayudante, y
la de Óliver le pone nombre y lo describe de verdad.

Todo se destapa en su escena con descubrir("<clave>") (fases_historia.rpy).
Los archivos de ejemplo no se tocan.
"""

import importlib

from django.db import migrations

GLEN_BASE = ('El tío materno de nuestra protagonista, brujo y prestigioso '
             'boticario de Celnaria. Se compromete a enseñarnos magia y quiere '
             'legarnos su negocio.')

# (clave, nombre, descripción, orden). Todos se conocen en el capítulo 1.
PERSONAJES = [
    ('cochero', 'El Cochero',
     'Hombre de pocas palabras que conduce el carro que lleva a nuestra '
     'protagonista hasta Celnaria. No parece muy amigo de las brujas.', 10),
    ('tio_glen', 'Tío Glen',
     GLEN_BASE + '\n\n**Parece que trabaja solo**', 20),
    ('oliver', '???',
     'Un chico misterioso y atractivo que ha aparecido en la tienda. Me '
     'pregunto qué querrá.', 30),
]

# (clave de la ficha, clave de la etapa, nombre nuevo, descripción nueva).
# Todas se destapan en el capítulo 2.
ETAPAS = [
    ('tio_glen', 'glen_tiene_ayudante', '',
     GLEN_BASE + '\n\nGlen tiene un ayudante llamado Óliver, y quiere que él '
     'nos ayude a adaptarnos.'),
    ('oliver', 'oliver_presentado', 'Óliver',
     'Un mago joven y atractivo que resulta ser el ayudante del tío Glen. De '
     'mal temperamento e ideas claras, parece respetar a su mentor aunque no '
     'teme discrepar con él. No le caemos bien y será nuestro vigilante en '
     'contra de su voluntad, por deseos de Glen.'),
]


def _personajes_de_ejemplo():
    """Los personajes que creó 0016, sacados de esa misma migración."""
    ejemplo = importlib.import_module(
        'juego_app.migrations.0016_entradas_biblioteca_ejemplo')
    return [fila for fila in ejemplo.ENTRADAS if fila[0] == 'personaje']


def poner_personajes(apps, schema_editor):
    EntradaBiblioteca = apps.get_model('juego_app', 'EntradaBiblioteca')
    EtapaEntrada = apps.get_model('juego_app', 'EtapaEntrada')
    Capitulo = apps.get_model('juego_app', 'Capitulo')

    # Fuera los de relleno, sólo los que creó 0016 y por nombre.
    for _, nombre, _, _, _ in _personajes_de_ejemplo():
        EntradaBiblioteca.objects.filter(
            categoria='personaje', nombre=nombre).delete()

    uno = Capitulo.objects.filter(numero=1).first()
    dos = Capitulo.objects.filter(numero=2).first()
    if uno is None or dos is None:
        return

    fichas = {}
    for clave, nombre, descripcion, orden in PERSONAJES:
        fichas[clave], _ = EntradaBiblioteca.objects.update_or_create(
            clave=clave,
            defaults={
                'categoria': 'personaje',
                'nombre': nombre,
                'descripcion': descripcion,
                'capitulo': uno,
                'orden': orden,
                'publicada': True,
            },
        )

    for ficha, clave, nombre, descripcion in ETAPAS:
        EtapaEntrada.objects.update_or_create(
            clave=clave,
            defaults={
                'entrada': fichas[ficha],
                'capitulo': dos,
                'orden': 10,
                'nombre': nombre,
                'descripcion': descripcion,
            },
        )


def recuperar_personajes_de_ejemplo(apps, schema_editor):
    EntradaBiblioteca = apps.get_model('juego_app', 'EntradaBiblioteca')
    Capitulo = apps.get_model('juego_app', 'Capitulo')

    # Las etapas se van con su ficha (CASCADE).
    EntradaBiblioteca.objects.filter(
        clave__in=[clave for clave, _, _, _ in PERSONAJES]).delete()

    for categoria, nombre, descripcion, numero, orden in _personajes_de_ejemplo():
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
        ('juego_app', '0034_etapas_de_fichas'),
    ]

    operations = [
        migrations.RunPython(poner_personajes, recuperar_personajes_de_ejemplo),
    ]
