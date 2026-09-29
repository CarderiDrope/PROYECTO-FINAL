"""Qué objetos lleva encima cada jugador.

Vive en su propio fichero, como capitulos.py y biblioteca.py, para poder
probarlo sin navegador.

La diferencia importante con la biblioteca: aquella no guarda nada, porque lo
descubierto se deduce del capítulo al que se ha llegado y no cambia nunca. El
inventario sí guarda, en ObjetoDeUsuario, porque tiene dos reglas que no se
pueden deducir del capítulo:

- Un objeto se coge una sola vez en la vida de la cuenta. Rehacer el capítulo
  donde aparece no da una segunda copia. Si el inventario se dedujese del
  capítulo alcanzado, repetir capítulos multiplicaría los objetos.

- Un objeto perdido por un fallo tiene que volver. Como la tabla del servidor
  manda sobre el fichero de guardado del navegador, basta con recargar: lo que
  diga esta tabla es lo que se ve, se haya estropeado lo que se haya
  estropeado en la partida.

Lo único que retira un objeto de la lista es haberlo usado. Y una vez usado no
vuelve, porque la fila sigue ahí marcada: es la misma fila la que impide
recogerlo otra vez.
"""

from django.db import IntegrityError, transaction

from .biblioteca import capitulos_alcanzados
from .models import CapituloCompletado, Objeto, ObjetoDeUsuario


def sincronizar_inventario(usuario):
    """Pone al día el inventario según por dónde va el jugador.

    Hace dos cosas, las dos idempotentes (repetirlas no cambia nada):

    1. Entrega los objetos de los capítulos a los que ya ha llegado y que
       todavía no tiene apuntados. Esto es lo que hace que, al recargar la
       página, vuelva un objeto que se hubiera perdido por un fallo en la
       partida guardada.

    2. Gasta los que tengan marcado un capítulo de uso que el jugador ya haya
       TERMINADO. Terminado, y no simplemente alcanzado: mientras está dentro
       de ese capítulo el objeto todavía le hace falta.

    Lo que nunca hace es devolver un objeto ya usado. Su fila sigue existiendo
    con usado=True, así que el paso 1 la encuentra y no crea ninguna nueva; por
    eso un objeto gastado no reaparece al repetir el capítulo donde se cogía.

    Se llama al abrir la página del inventario. Es barato (dos consultas y, en
    la inmensa mayoría de visitas, ninguna escritura) y tiene la ventaja de que
    el inventario se arregla solo con recargar, sin que el jugador tenga que
    hacer nada.
    """
    alcanzados = capitulos_alcanzados(usuario)
    if not alcanzados:
        # Cuenta que no ha jugado nada: no hay nada que entregar ni que gastar.
        return

    # Lo que ya está apuntado, usado o no. La clave de que no se dupliquen.
    ya_tiene = set(
        ObjetoDeUsuario.objects
        .filter(usuario=usuario)
        .values_list('objeto_id', flat=True)
    )

    candidatos = (Objeto.objects
                  .filter(publicado=True,
                          capitulo_obtencion__publicado=True,
                          capitulo_obtencion__numero__in=alcanzados)
                  .exclude(pk__in=ya_tiene))

    for objeto in candidatos:
        try:
            # Con transaction.atomic para que un choque con otra pestaña no
            # deje la transacción rota: sin él, en PostgreSQL el IntegrityError
            # invalidaría todo lo que viniera después.
            with transaction.atomic():
                ObjetoDeUsuario.objects.create(usuario=usuario, objeto=objeto)
        except IntegrityError:
            # Dos pestañas abiertas a la vez han intentado entregarlo. La
            # restricción de la base de datos ha hecho su trabajo y sólo ha
            # entrado una: aquí no hay nada que arreglar.
            pass

    _gastar_los_que_toquen(usuario)


def _gastar_los_que_toquen(usuario):
    """Marca como usados los objetos cuyo capítulo de uso ya está terminado."""
    terminados = set(
        CapituloCompletado.objects
        .filter(usuario=usuario)
        .values_list('capitulo__numero', flat=True)
    )
    if not terminados:
        return

    pendientes = (ObjetoDeUsuario.objects
                  .filter(usuario=usuario, usado=False,
                          objeto__capitulo_uso__numero__in=terminados)
                  .select_related('objeto'))

    for fila in pendientes:
        fila.marcar_usado()


def inventario_de(usuario, sincronizar=True):
    """Lo que el jugador lleva encima y lo que ya ha gastado.

    Devuelve (objetos, usados): dos listas de diccionarios listas para la
    plantilla. La primera es el inventario de verdad; la segunda es el
    historial, que se enseña aparte y apagado para que se entienda que ya no se
    tiene.
    """
    if sincronizar:
        sincronizar_inventario(usuario)

    objetos = []
    usados = []

    filas = (ObjetoDeUsuario.objects
             .filter(usuario=usuario, objeto__publicado=True)
             .select_related('objeto', 'objeto__capitulo_obtencion'))

    for fila in filas:
        datos = {
            'clave': fila.objeto.clave,
            # Hace falta para poder reordenar la lista despues de juntar lo
            # que se lleva con lo gastado (ver inventario_en_rejilla).
            'orden': fila.objeto.orden,
            'nombre': fila.objeto.nombre,
            'descripcion': fila.objeto.descripcion,
            'icono': fila.objeto.icono or '🎒',
            'capitulo_numero': fila.objeto.capitulo_obtencion.numero,
            'capitulo_titulo': fila.objeto.capitulo_obtencion.titulo,
            'obtenido_en': fila.obtenido_en,
            'usado_en': fila.usado_en,
        }
        (usados if fila.usado else objetos).append(datos)

    return objetos, usados


# --------------------------------------------------------------------------- #
# Entradas para el juego
# --------------------------------------------------------------------------- #
#
# Las dos funciones de abajo son las que usará el guion de Ren'Py cuando la
# historia esté escrita, a través de la API: dan el objeto en el momento exacto
# en que el jugador lo encuentra o un personaje se lo entrega, en vez de
# esperar a deducirlo del capítulo. Mientras tanto, sincronizar_inventario()
# hace ese trabajo por capítulos para que la sección funcione ya.


def entregar_objeto(usuario, clave):
    """Da un objeto al jugador. Devuelve (fila, entregado_ahora).

    Es la operación de "coger" del juego, y cumple la regla de una sola vez:
    si la cuenta ya lo tuvo alguna vez, devuelve la fila que ya había y
    entregado_ahora=False, tanto si el objeto sigue en el inventario como si ya
    se gastó. Un objeto usado no se puede volver a coger.
    """
    objeto = Objeto.objects.filter(clave=clave, publicado=True).first()
    if objeto is None:
        return None, False

    fila, creada = ObjetoDeUsuario.objects.get_or_create(
        usuario=usuario, objeto=objeto
    )
    return fila, creada


def usar_objeto(usuario, clave):
    """Gasta un objeto del inventario. Devuelve (fila, usado_ahora).

    Devuelve usado_ahora=False si el jugador no lo tiene o si ya estaba
    gastado, para que el juego pueda distinguir esos casos.
    """
    fila = (ObjetoDeUsuario.objects
            .filter(usuario=usuario, objeto__clave=clave)
            .select_related('objeto')
            .first())
    if fila is None or fila.usado:
        return fila, False

    fila.marcar_usado()
    return fila, True


def inventario_en_rejilla(usuario, sincronizar=True):
    """Todo lo del jugador en una sola lista, marcando lo que ya se gastó.

    La pagina del inventario pinta una unica rejilla de casillas y deja que el
    navegador filtre entre "sin usar", "usados" y "todos". Para eso necesita
    los dos grupos juntos y en un orden estable: si cada pestaña reordenase las
    casillas, un objeto cambiaria de sitio al cambiar de pestaña y costaria
    encontrarlo.

    Por eso se reordena por el mismo criterio que el catalogo (orden y nombre),
    y no por si esta gastado o no.
    """
    objetos, usados = inventario_de(usuario, sincronizar=sincronizar)

    rejilla = [{**o, 'usado': False} for o in objetos]
    rejilla += [{**o, 'usado': True} for o in usados]
    rejilla.sort(key=lambda o: (o['orden'], o['nombre']))

    return rejilla, len(objetos), len(usados)
