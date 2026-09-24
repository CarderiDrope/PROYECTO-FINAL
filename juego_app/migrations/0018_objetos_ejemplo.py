"""Deja el inventario con objetos de ejemplo.

IMPORTANTE: igual que las fichas de la biblioteca, esto es material de relleno.
La historia no está escrita, así que estos objetos están para poder ver el
inventario funcionando con datos parecidos a los de verdad. Se cambian desde el
panel de administración cuando haya historia.

El reparto está pensado para que se vean los cuatro casos del inventario:

  - Linterna de bolsillo: se coge en el capítulo 1 y no se gasta nunca. Es el
    objeto que se queda en la lista para siempre.
  - Llave oxidada: se coge en el capítulo 1 y se gasta en el 2. Es el que
    enseña el ciclo entero: aparece, se lleva un rato y desaparece al usarlo.
  - Ficha de la biblioteca: se coge en el 2 y se gasta en el 3, que todavía no
    está publicado. Sirve para ver un objeto que se lleva encima sin haber
    llegado aún al momento de gastarlo.
  - Moneda de cara doble: se coge en el 2 y no se gasta.
  - Cristal del observatorio: se coge en el 3, sin publicar. No se puede
    conseguir todavía; comprueba que lo no publicado no se entrega.
"""

from django.db import migrations

# (clave, nombre, icono, descripción, capítulo donde se coge,
#  capítulo donde se gasta o None, orden)
OBJETOS = [
    ('linterna_bolsillo', 'Linterna de bolsillo', '🔦',
     'Pequeña, de las de llavero, con la pila medio gastada. Alumbra poco, '
     'pero alumbra, y en este sitio eso ya es mucho.',
     1, None, 10),

    ('llave_oxidada', 'Llave oxidada', '🗝️',
     'Estaba encajada en el marco de la puerta del pasillo este. No abre la '
     'habitación en la que despertaste, así que abre otra cosa.',
     1, 2, 20),

    ('ficha_biblioteca', 'Ficha de la biblioteca', '🏷️',
     'Una ficha de cartón con una signatura escrita a mano. El bibliotecario '
     'te la dio sin decir para qué, y cambió de tema cuando preguntaste.',
     2, 3, 30),

    ('moneda_cara_doble', 'Moneda de cara doble', '🪙',
     'Tiene la misma cara por los dos lados. Da igual cuántas veces la tires: '
     'siempre sale lo mismo, y eso empieza a resultar incómodo.',
     2, None, 40),

    ('cristal_observatorio', 'Cristal del observatorio', '💎',
     'Objeto de ejemplo de un capítulo todavía sin publicar.',
     3, None, 50),
]


def crear_objetos(apps, schema_editor):
    Capitulo = apps.get_model('juego_app', 'Capitulo')
    Objeto = apps.get_model('juego_app', 'Objeto')

    for clave, nombre, icono, descripcion, donde, uso, orden in OBJETOS:
        obtencion = Capitulo.objects.filter(numero=donde).first()
        if obtencion is None:
            # Si ese capítulo no existe, el objeto no tiene dónde aparecer.
            continue

        Objeto.objects.get_or_create(
            clave=clave,
            defaults={
                'nombre': nombre,
                'icono': icono,
                'descripcion': descripcion,
                'capitulo_obtencion': obtencion,
                'capitulo_uso': (Capitulo.objects.filter(numero=uso).first()
                                 if uso is not None else None),
                'orden': orden,
                'publicado': True,
            },
        )


def borrar_objetos(apps, schema_editor):
    Objeto = apps.get_model('juego_app', 'Objeto')
    Objeto.objects.filter(
        clave__in=[clave for clave, *_ in OBJETOS]
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('juego_app', '0017_objeto_objetodeusuario'),
    ]

    operations = [
        migrations.RunPython(crear_objetos, borrar_objetos),
    ]
