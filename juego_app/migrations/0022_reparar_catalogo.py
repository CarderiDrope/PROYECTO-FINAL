"""Vuelve a crear las fichas de la biblioteca y los objetos que se perdieron.

Qué pasó
--------
EntradaBiblioteca y Objeto apuntan a Capitulo con on_delete=CASCADE, que es lo
correcto: una ficha que describe un lugar del capítulo 2 no tiene sentido sin
ese capítulo. Pero eso significa que borrar un capítulo se lleva por delante
todo lo que cuelga de él.

En algún momento los capítulos se borraron y se volvieron a crear (se nota en
que sus identificadores internos empiezan en 4 y no en 1), y con ellos
desaparecieron las 12 fichas de la migración 0016 y los 5 objetos de la 0018.
Como esas dos migraciones ya constaban como aplicadas, no se volvían a
ejecutar: la base se quedaba con las tablas vacías y la web enseñaba "0 de 0"
en biblioteca e inventario por mucho que el jugador terminase capítulos.

Cómo se repara
--------------
Reutilizando las funciones de aquellas dos migraciones. Las dos crean sus
filas con get_or_create, así que esto es inofensivo: en una base recién hecha,
donde 0016 y 0018 ya las habrán creado, esta migración no hace nada.

Cómo evitar que vuelva a pasar
------------------------------
No borrar capítulos. Si hay que corregir uno, se edita; y si de verdad hay que
quitarlo, desmarcar "publicado" lo esconde sin arrastrar nada. El panel de
administración avisa de lo que se va a borrar en cascada antes de confirmar.
"""

import importlib

from django.db import migrations


def reparar(apps, schema_editor):
    # import_module y no un import normal: el nombre de estos módulos empieza
    # por un número, así que no se puede escribir en un "from ... import".
    biblioteca = importlib.import_module(
        'juego_app.migrations.0016_entradas_biblioteca_ejemplo'
    )
    inventario = importlib.import_module(
        'juego_app.migrations.0018_objetos_ejemplo'
    )

    biblioteca.crear_entradas(apps, schema_editor)
    inventario.crear_objetos(apps, schema_editor)


class Migration(migrations.Migration):

    dependencies = [
        ('juego_app', '0021_paquetes_pa_ejemplo'),
    ]

    operations = [
        # Sin vuelta atrás: deshacer una reparación sería volver a romperlo.
        migrations.RunPython(reparar, migrations.RunPython.noop),
    ]
