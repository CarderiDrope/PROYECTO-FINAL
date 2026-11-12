"""Los lugares de verdad del capítulo 1, en lugar de los de relleno.

Los lugares de 0016_entradas_biblioteca_ejemplo eran de ejemplo ("La
habitación cerrada", "El pasillo este"...) y no tenían nada que ver con la
historia. Se retiran y entran los cinco sitios por los que pasa la
protagonista en el capítulo 1.

Los cinco llevan clave: no se desbloquean al empezar el capítulo, sino en la
escena en que aparecen, cuando el guion llama a descubrir("<clave>") (ver
fases_historia.rpy). Los personajes y archivos de ejemplo no se tocan.
"""

import importlib

from django.db import migrations

# (clave, nombre, descripción, orden). Todos del capítulo 1.
LUGARES = [
    ('campos_celnaria', 'Los Campos de Celnaria',
     'Vasto paisaje que rodea las inmediaciones de la hermosa y mágica ciudad '
     'Celnaria. Nuestra protagonista tuvo que cruzarlos al comienzo de su '
     'aventura.', 10),
    ('celnaria', 'Celnaria',
     'Ciudad pequeña y nueva. Lugar de entretenimiento de los nobles y hogar '
     'de los brujos y magos.', 20),
    ('barrio_principal', 'Barrio Principal',
     'Núcleo de Celnaria. La tienda de Glen y otros muchos comercios están en '
     'esta zona.', 30),
    ('la_botica', 'La Botica',
     'La tienda mágica del tío Glen. Aquí es donde vive nuestra protagonista '
     'y su pariente, y donde se vende a la clientela toda clase de remedios y '
     'pócimas.', 40),
    ('el_dormitorio', 'El Dormitorio',
     'Habitación de arriba de La Botica. Glen la ha modificado para darle '
     'privacidad a su sobrina, proporcionándole una cama y un arcón donde '
     'guardar sus pertenencias.', 50),
]


def _lugares_de_ejemplo():
    """Los lugares que creó 0016, sacados de esa misma migración."""
    ejemplo = importlib.import_module(
        'juego_app.migrations.0016_entradas_biblioteca_ejemplo')
    return [fila for fila in ejemplo.ENTRADAS if fila[0] == 'lugar']


def poner_lugares(apps, schema_editor):
    EntradaBiblioteca = apps.get_model('juego_app', 'EntradaBiblioteca')
    Capitulo = apps.get_model('juego_app', 'Capitulo')

    # Fuera los de relleno. Sólo los que creó 0016, por nombre: si alguien ha
    # añadido lugares propios desde el admin, se quedan.
    for _, nombre, _, _, _ in _lugares_de_ejemplo():
        EntradaBiblioteca.objects.filter(categoria='lugar', nombre=nombre).delete()

    capitulo = Capitulo.objects.filter(numero=1).first()
    if capitulo is None:
        return

    for clave, nombre, descripcion, orden in LUGARES:
        EntradaBiblioteca.objects.update_or_create(
            categoria='lugar', nombre=nombre,
            defaults={
                'clave': clave,
                'descripcion': descripcion,
                'capitulo': capitulo,
                'orden': orden,
                'publicada': True,
            },
        )


def recuperar_lugares_de_ejemplo(apps, schema_editor):
    EntradaBiblioteca = apps.get_model('juego_app', 'EntradaBiblioteca')
    Capitulo = apps.get_model('juego_app', 'Capitulo')

    EntradaBiblioteca.objects.filter(
        clave__in=[clave for clave, _, _, _ in LUGARES]).delete()

    for categoria, nombre, descripcion, numero, orden in _lugares_de_ejemplo():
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
        ('juego_app', '0031_entrada_clave_y_descubiertas'),
    ]

    operations = [
        migrations.RunPython(poner_lugares, recuperar_lugares_de_ejemplo),
    ]
