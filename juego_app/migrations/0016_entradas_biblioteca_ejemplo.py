"""Deja la biblioteca poblada con fichas de ejemplo.

IMPORTANTE: esto es material de relleno. La historia todavía no está escrita,
así que estas fichas están para poder ver la sección funcionando (los apartados
vacíos, los que se van desbloqueando y el contador de lo que falta) con datos
que se parezcan a los de verdad.

Cuando la historia exista, lo normal será cambiarlas desde el panel de
administración, que es donde se gestionan. Van en una migración, y no a mano en
el admin, por lo mismo que los capítulos: para que cualquier copia del proyecto
arranque con algo que enseñar.

El reparto por capítulos es el que hace visible el mecanismo:

  - Capítulo 1 (publicado): lo que ve enseguida quien empieza a jugar.
  - Capítulo 2 (publicado): aparece al llegar al segundo capítulo.
  - Capítulo 3 (sin publicar): no se desbloquea nunca de momento; sirve para
    comprobar que lo que no está publicado no se cuela en los contadores.
"""

from django.db import migrations

# (categoría, nombre, descripción, número de capítulo, orden)
ENTRADAS = [
    # --- Capítulo 1: El despertar ---------------------------------------
    ('lugar', 'La habitación cerrada',
     'Cuatro paredes, una cama y una puerta que no abre desde dentro. Es lo '
     'primero que ves al despertar, y durante un rato es todo el mundo que '
     'tienes.', 1, 10),
    ('lugar', 'El pasillo este',
     'Un corredor largo, con las luces parpadeando cada pocos metros. Las '
     'puertas están numeradas, pero los números no siguen ningún orden que '
     'tenga sentido.', 1, 20),
    ('personaje', 'La voz del intercomunicador',
     'Habla con calma y sabe tu nombre. No dice el suyo, y cuando se le '
     'pregunta cambia de tema como si no hubiera oído nada.', 1, 10),
    ('archivo', 'Nota arrugada',
     'Estaba bajo la almohada, escrita a mano y con mucha prisa: "No te fíes '
     'de la primera puerta que se abra sola".', 1, 10),

    # --- Capítulo 2: La biblioteca --------------------------------------
    ('lugar', 'La biblioteca',
     'Tres pisos de estanterías y ni una ventana. Los libros están ordenados '
     'por un criterio que no es alfabético ni temático, y alguien se ha '
     'tomado muchas molestias en que así sea.', 2, 30),
    ('lugar', 'El patio interior',
     'El único sitio del edificio donde se ve el cielo. Llueve casi siempre, '
     'y aun así las baldosas están secas.', 2, 40),
    ('personaje', 'El bibliotecario',
     'Lleva aquí más tiempo del que admite. Responde a todo lo que le '
     'preguntes, siempre que se lo preguntes exactamente bien.', 2, 20),
    ('archivo', 'Diario de la primera planta',
     'Las últimas doce páginas están escritas con la misma letra, la misma '
     'fecha y la misma frase. La decimotercera está arrancada.', 2, 20),
    ('archivo', 'Carta sin remitente',
     'Va dirigida a ti, con tu nombre completo, y está fechada tres años '
     'antes de que llegaras aquí.', 2, 30),

    # --- Capítulo 3: por escribir (sin publicar) ------------------------
    ('lugar', 'El observatorio',
     'Ficha de ejemplo de un capítulo todavía sin publicar.', 3, 50),
    ('personaje', 'La silueta encapuchada',
     'Ficha de ejemplo de un capítulo todavía sin publicar.', 3, 30),
    ('archivo', 'Expediente 07',
     'Ficha de ejemplo de un capítulo todavía sin publicar.', 3, 40),
]


def crear_entradas(apps, schema_editor):
    Capitulo = apps.get_model('juego_app', 'Capitulo')
    EntradaBiblioteca = apps.get_model('juego_app', 'EntradaBiblioteca')

    for categoria, nombre, descripcion, numero, orden in ENTRADAS:
        capitulo = Capitulo.objects.filter(numero=numero).first()
        if capitulo is None:
            # Si alguien ha borrado ese capítulo, la ficha no tiene dónde
            # colgarse. Se salta en vez de romper la migración.
            continue

        EntradaBiblioteca.objects.get_or_create(
            categoria=categoria,
            nombre=nombre,
            defaults={
                'descripcion': descripcion,
                'capitulo': capitulo,
                'orden': orden,
                'publicada': True,
            },
        )


def borrar_entradas(apps, schema_editor):
    EntradaBiblioteca = apps.get_model('juego_app', 'EntradaBiblioteca')
    for categoria, nombre, _, _, _ in ENTRADAS:
        EntradaBiblioteca.objects.filter(
            categoria=categoria, nombre=nombre
        ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('juego_app', '0015_entradabiblioteca'),
    ]

    operations = [
        migrations.RunPython(crear_entradas, borrar_entradas),
    ]
