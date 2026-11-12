"""Apunta como descubiertas las fichas con clave de los capítulos ya terminados.

Hasta ahora, una ficha con clave contaba como descubierta también si el
jugador había terminado su capítulo. Eso servía para que quien terminó el
capítulo 1 antes de que existiera descubrir() no se quedase sin sus lugares.
Pero hacía imposible volver a taparlas al repetir el capítulo desde cero, así
que esa regla se ha quitado (ver biblioteca.py).

Para que nadie pierda nada con el cambio, aquí se apuntan de una vez, en
EntradaDescubierta, las fichas que esa regla le estaba enseñando. Se saltan
las de un capítulo que el jugador está repitiendo ahora mismo (o uno
anterior): esas tienen que destaparse otra vez al pasar por cada escena.
"""

from django.db import migrations


def apuntar(apps, schema_editor):
    CapituloCompletado = apps.get_model('juego_app', 'CapituloCompletado')
    EntradaBiblioteca = apps.get_model('juego_app', 'EntradaBiblioteca')
    EntradaDescubierta = apps.get_model('juego_app', 'EntradaDescubierta')
    PartidaUsuario = apps.get_model('juego_app', 'PartidaUsuario')

    # Desde qué capítulo está repitiendo cada cuenta, si está repitiendo.
    repitiendo_desde = dict(
        PartidaUsuario.objects
        .filter(capitulo_en_curso=True, capitulo_actual__isnull=False)
        .values_list('usuario_id', 'capitulo_actual__numero')
    )

    for completado in CapituloCompletado.objects.select_related('capitulo'):
        numero = completado.capitulo.numero
        desde = repitiendo_desde.get(completado.usuario_id)
        if desde is not None and numero >= desde:
            continue

        fichas = (EntradaBiblioteca.objects
                  .filter(capitulo_id=completado.capitulo_id,
                          clave__isnull=False)
                  .exclude(clave=''))
        for ficha in fichas:
            EntradaDescubierta.objects.get_or_create(
                usuario_id=completado.usuario_id, entrada=ficha)


class Migration(migrations.Migration):

    dependencies = [
        ('juego_app', '0032_lugares_del_capitulo_1'),
    ]

    operations = [
        # Deshacerla no borra nada: no se puede distinguir lo apuntado aquí de
        # lo que el jugador descubrió jugando.
        migrations.RunPython(apuntar, migrations.RunPython.noop),
    ]
