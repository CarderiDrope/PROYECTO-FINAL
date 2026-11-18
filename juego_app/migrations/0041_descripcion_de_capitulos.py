"""Cada capítulo lleva su descripción, que se lee en el banner de la portada.

Antes el banner sólo decía en qué punto estaba el jugador ("Es por donde te
toca seguir"...). Ahora cuenta de qué va cada capítulo. Los textos se ponen
aquí, y no a mano en el admin, para que estén en cualquier copia del
proyecto.
"""

from django.db import migrations, models

DESCRIPCIONES = {
    1: 'Llegas a la ciudad por primera vez. ¿Qué secretos habrá?',
    2: '¿Quién es ese extraño chico? ¿Y qué es lo que querrá?',
    3: 'Decides ir con Oliver. ¿A dónde querrá llevarte?',
}


def poner_descripciones(apps, schema_editor):
    Capitulo = apps.get_model('juego_app', 'Capitulo')
    for numero, texto in DESCRIPCIONES.items():
        Capitulo.objects.filter(numero=numero).update(descripcion=texto)


def quitar_descripciones(apps, schema_editor):
    # El campo desaparece al deshacer el AddField; no hay nada que limpiar.
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('juego_app', '0040_hatillo_y_llave'),
    ]

    operations = [
        migrations.AddField(
            model_name='capitulo',
            name='descripcion',
            field=models.CharField(blank=True, max_length=200,
                                   verbose_name='descripción'),
        ),
        migrations.RunPython(poner_descripciones, quitar_descripciones),
    ]
