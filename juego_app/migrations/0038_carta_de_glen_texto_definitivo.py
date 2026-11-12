"""Nombre y descripción definitivos de la carta de Glen.

0037 la creó con el texto completo de la carta. La ficha queda finalmente
como una nota de la protagonista sobre ella, no la carta en sí.
"""

from django.db import migrations

NUEVO = (
    'Carta de Tío Glen',
    'Última misiva del Tío Glen. La guardo con especial cariño, pues es la '
    'carta donde me invitó a vivir con él oficialmente.',
)


def poner_texto(apps, schema_editor):
    EntradaBiblioteca = apps.get_model('juego_app', 'EntradaBiblioteca')
    nombre, descripcion = NUEVO
    EntradaBiblioteca.objects.filter(clave='carta_glen').update(
        nombre=nombre, descripcion=descripcion)


def recuperar_texto(apps, schema_editor):
    # El de 0037, sacado de la propia migración para no repetirlo aquí.
    import importlib
    anterior = importlib.import_module('juego_app.migrations.0037_carta_de_glen')
    _, nombre, descripcion, _ = anterior.CARTA
    EntradaBiblioteca = apps.get_model('juego_app', 'EntradaBiblioteca')
    EntradaBiblioteca.objects.filter(clave='carta_glen').update(
        nombre=nombre, descripcion=descripcion)


class Migration(migrations.Migration):

    dependencies = [
        ('juego_app', '0037_carta_de_glen'),
    ]

    operations = [
        migrations.RunPython(poner_texto, recuperar_texto),
    ]
