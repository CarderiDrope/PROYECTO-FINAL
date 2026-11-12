"""Pone a los capítulos sus títulos definitivos.

Los de 0006_capitulos_iniciales eran provisionales y ya no coincidían con lo
que cuenta el juego: el capítulo 1 se anunciaba en Ren'Py como "La llegada"
mientras la web decía "El despertar". Ahora la web y el rótulo del juego
(capitulos.rpy) dicen lo mismo.

Va en una migración por lo mismo que los capítulos iniciales: así se aplica
en cualquier copia del proyecto, no sólo en la base de datos de quien lo
cambie en el admin.
"""

from django.db import migrations

# numero: (título nuevo, título anterior)
TITULOS = {
    1: ('La llegada', 'El despertar'),
    2: ('El compañero', 'La biblioteca'),
    3: ('La ciudad', 'Por decidir'),
}


def poner_titulos(apps, schema_editor):
    Capitulo = apps.get_model('juego_app', 'Capitulo')
    for numero, (nuevo, _) in TITULOS.items():
        Capitulo.objects.filter(numero=numero).update(titulo=nuevo)


def recuperar_titulos(apps, schema_editor):
    Capitulo = apps.get_model('juego_app', 'Capitulo')
    for numero, (_, anterior) in TITULOS.items():
        Capitulo.objects.filter(numero=numero).update(titulo=anterior)


class Migration(migrations.Migration):

    dependencies = [
        ('juego_app', '0029_delete_finalalcanzado'),
    ]

    operations = [
        migrations.RunPython(poner_titulos, recuperar_titulos),
    ]
