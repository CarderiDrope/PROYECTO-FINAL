"""Deja la tienda con los paquetes de PA de ejemplo.

Como los capítulos, las fichas de la biblioteca y los objetos: van en una
migración para que cualquier copia del proyecto arranque con la sección ya
poblada, y se editan después desde el panel de administración.

Los precios están calculados para que el paquete grande salga mejor que el
pequeño, que es como funciona cualquier tienda de este tipo: 500 PA por 0,99 €
son 505 PA por euro, y 12.000 por 9,99 € son 1.201. Así la tienda enseña algo
que se entiende de un vistazo aunque no se pueda comprar nada.

Recuerda que la tienda es una maqueta: no hay pasarela de pago ni forma de que
esto sume PA a ninguna cuenta.
"""

from decimal import Decimal

from django.db import migrations

# (nombre, icono, descripción, PA, precio, destacado, orden)
PAQUETES = [
    ('Puñado de PA', '✨',
     'Para rematar una tarde que se quedó a medias.',
     500, Decimal('0.99'), False, 10),

    ('Bolsa de PA', '🎒',
     'El doble de PA por poco más del doble de precio.',
     1200, Decimal('1.99'), False, 20),

    ('Cofre de PA', '🧰',
     'El equilibrio entre lo que cuesta y lo que cunde.',
     3500, Decimal('4.99'), True, 30),

    ('Baúl de PA', '📦',
     'Para varias semanas de historia sin mirar el contador.',
     8000, Decimal('7.99'), False, 40),

    ('Alijo de PA', '💎',
     'El mejor precio por punto. Para quien no quiere parar.',
     12000, Decimal('9.99'), False, 50),
]


def crear_paquetes(apps, schema_editor):
    PaquetePA = apps.get_model('juego_app', 'PaquetePA')

    for nombre, icono, descripcion, pa, precio, destacado, orden in PAQUETES:
        PaquetePA.objects.get_or_create(
            nombre=nombre,
            defaults={
                'icono': icono,
                'descripcion': descripcion,
                'cantidad_pa': pa,
                'precio': precio,
                'destacado': destacado,
                'orden': orden,
                'publicado': True,
            },
        )


def borrar_paquetes(apps, schema_editor):
    PaquetePA = apps.get_model('juego_app', 'PaquetePA')
    PaquetePA.objects.filter(
        nombre__in=[nombre for nombre, *_ in PAQUETES]
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('juego_app', '0020_paquetepa'),
    ]

    operations = [
        migrations.RunPython(crear_paquetes, borrar_paquetes),
    ]
