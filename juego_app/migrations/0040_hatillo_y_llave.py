"""Los objetos de verdad del capítulo 1, en lugar de los de relleno.

Los de 0018_objetos_ejemplo (la linterna, la moneda...) eran de ejemplo y se
retiran, igual que se hizo con las fichas de la biblioteca. Con ellos se van
las filas de inventario que los jugadores tuvieran de esos objetos: eran de
mentira, y sin borrarlas el PROTECT de ObjetoDeUsuario no dejaría retirarlos.

Entran dos:

- El hatillo con la ropa de la protagonista. Lo lleva desde el principio del
  capítulo 1 (es un objeto por capítulo) y se gasta, y sale en gris, cuando
  guarda la ropa en el arcón: gastar("hatillo") en fases_historia.rpy.

- La llave del arcón que le da Glen. Es de escena: sólo aparece cuando el
  guion llama a coger("llave_arcon"). Y no se gasta nunca: la lleva siempre.
"""

import importlib

from django.db import migrations

# (clave, nombre, icono, descripción, capítulo, capítulo de uso, en escena, orden)
OBJETOS = [
    ('hatillo', 'Hatillo', '🎒',
     'El hatillo con la ropa que se ha traído de casa: su mejor vestido y sus '
     'zapatos nuevos. No es mucho, pero es todo lo suyo.',
     1, 1, False, 10),
    ('llave_arcon', 'Llave del arcón', '🗝️',
     'Una pequeña llave de hierro que le dio el tío Glen para que guarde sus '
     'cosas en el arcón de su dormitorio. La lleva siempre encima.',
     1, None, True, 20),
]


def _claves_de_ejemplo():
    ejemplo = importlib.import_module('juego_app.migrations.0018_objetos_ejemplo')
    return [fila[0] for fila in ejemplo.OBJETOS]


def poner_objetos(apps, schema_editor):
    Capitulo = apps.get_model('juego_app', 'Capitulo')
    Objeto = apps.get_model('juego_app', 'Objeto')
    ObjetoDeUsuario = apps.get_model('juego_app', 'ObjetoDeUsuario')

    ejemplo = _claves_de_ejemplo()
    ObjetoDeUsuario.objects.filter(objeto__clave__in=ejemplo).delete()
    Objeto.objects.filter(clave__in=ejemplo).delete()

    for (clave, nombre, icono, descripcion, donde, uso, en_escena,
         orden) in OBJETOS:
        obtencion = Capitulo.objects.filter(numero=donde).first()
        if obtencion is None:
            continue
        Objeto.objects.update_or_create(
            clave=clave,
            defaults={
                'nombre': nombre,
                'icono': icono,
                'descripcion': descripcion,
                'capitulo_obtencion': obtencion,
                'capitulo_uso': (Capitulo.objects.filter(numero=uso).first()
                                 if uso is not None else None),
                'en_escena': en_escena,
                'orden': orden,
                'publicado': True,
            },
        )


def recuperar_objetos_de_ejemplo(apps, schema_editor):
    Objeto = apps.get_model('juego_app', 'Objeto')
    ObjetoDeUsuario = apps.get_model('juego_app', 'ObjetoDeUsuario')

    claves = [fila[0] for fila in OBJETOS]
    ObjetoDeUsuario.objects.filter(objeto__clave__in=claves).delete()
    Objeto.objects.filter(clave__in=claves).delete()

    ejemplo = importlib.import_module('juego_app.migrations.0018_objetos_ejemplo')
    ejemplo.crear_objetos(apps, schema_editor)


class Migration(migrations.Migration):

    dependencies = [
        ('juego_app', '0039_objeto_en_escena'),
    ]

    operations = [
        migrations.RunPython(poner_objetos, recuperar_objetos_de_ejemplo),
    ]
