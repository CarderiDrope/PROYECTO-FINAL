"""Carga las traducciones del contenido (traducciones_contenido.json).

Cada clave del JSON es "Modelo:identificador" y apunta a un registro:

    Capitulo:<numero>, EntradaBiblioteca:<clave>, EtapaEntrada:<clave>,
    Objeto:<clave>, Noticia:<id>, PaquetePA:<cantidad_pa>

Lo que no exista en la base de datos se salta (una base de datos nueva puede
no tener noticias, por ejemplo). Para cambiar una traducción después, se hace
desde el panel de administración, en el campo "traducciones".
"""

import json
from pathlib import Path

from django.db import migrations

FICHERO = Path(__file__).resolve().parent.parent / 'traducciones_contenido.json'

BUSCAR_POR = {
    'Capitulo': 'numero',
    'EntradaBiblioteca': 'clave',
    'EtapaEntrada': 'clave',
    'Objeto': 'clave',
    'Noticia': 'pk',
    'PaquetePA': 'cantidad_pa',
}


def cargar(apps, schema_editor):
    datos = json.loads(FICHERO.read_text(encoding='utf-8'))
    for clave, traducciones in datos.items():
        if clave.startswith('_'):
            continue
        modelo, identificador = clave.split(':', 1)
        Modelo = apps.get_model('juego_app', modelo)
        campo = BUSCAR_POR[modelo]
        if campo in ('numero', 'pk', 'cantidad_pa'):
            identificador = int(identificador)
        registro = Modelo.objects.filter(**{campo: identificador}).first()
        if registro is None:
            continue
        registro.traducciones = traducciones
        registro.save(update_fields=['traducciones'])


def vaciar(apps, schema_editor):
    for modelo in BUSCAR_POR:
        apps.get_model('juego_app', modelo).objects.update(traducciones={})


class Migration(migrations.Migration):

    dependencies = [
        ('juego_app', '0046_contenido_traducible'),
    ]

    operations = [
        migrations.RunPython(cargar, vaciar),
    ]
