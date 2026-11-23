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

La excepción es repetir un capítulo desde cero (la repetición OFICIAL): igual
que en la biblioteca, el inventario vuelve a como estaba al empezar ese
capítulo. Lo conseguido en él y en los siguientes se quita, y lo que se gastó
en ellos vuelve sin gastar (ver olvidar_desde_capitulo). No duplica nada: se
vuelve a conseguir al pasar otra vez por la escena, y sigue siendo una sola
fila por objeto.

Hay dos formas de conseguir un objeto:

- Por capítulo: aparece en cuanto el jugador llega a él.
- En una escena (Objeto.en_escena): sólo cuando el guion llama a
  coger("clave"). Y se gasta en su escena con gastar("clave"), o al terminar
  su capítulo de uso si lo tiene.
"""

from django.db import IntegrityError, transaction

from .biblioteca import capitulos_alcanzados
from .models import (CapituloCompletado, Objeto, ObjetoDeUsuario,
                     PartidaUsuario)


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

    # Los de escena no: esos los da el guion con coger() en su momento.
    candidatos = (Objeto.objects
                  .filter(publicado=True, en_escena=False,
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

    # Si está repitiendo un capítulo, ése y los siguientes no cuentan como
    # terminados mientras tanto: es como si aún no se hubieran jugado. Si no,
    # lo que se acaba de devolver al empezar la repetición se volvería a
    # gastar solo.
    desde = _repitiendo_desde(usuario)
    if desde is not None:
        terminados = {n for n in terminados if n < desde}

    if not terminados:
        return

    pendientes = (ObjetoDeUsuario.objects
                  .filter(usuario=usuario, usado=False,
                          objeto__capitulo_uso__numero__in=terminados)
                  .select_related('objeto'))

    for fila in pendientes:
        fila.marcar_usado()


def _repitiendo_desde(usuario):
    """Número del capítulo que el jugador tiene a medias, o None."""
    return (PartidaUsuario.objects
            .filter(usuario=usuario, capitulo_en_curso=True)
            .values_list('capitulo_actual__numero', flat=True)
            .first())


def olvidar_desde_capitulo(usuario, numero):
    """Devuelve el inventario a como estaba al empezar el capítulo `numero`.

    Se llama al repetir un capítulo desde cero (inicio_juego con
    ?capitulo=N), igual que su gemela de biblioteca.py:

    - Lo conseguido en ese capítulo o en uno posterior se quita. Los objetos
      por capítulo reaparecen solos al llegar otra vez; los de escena, cuando
      el guion vuelva a llamar a coger().
    - Lo conseguido antes pero gastado en ese capítulo o en uno posterior
      vuelve sin gastar.

    Lo de capítulos anteriores no se toca.
    """
    (ObjetoDeUsuario.objects
     .filter(usuario=usuario,
             objeto__capitulo_obtencion__numero__gte=numero)
     .delete())
    (ObjetoDeUsuario.objects
     .filter(usuario=usuario, usado=True,
             objeto__capitulo_uso__numero__gte=numero)
     .update(usado=False, usado_en=None))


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
            'nombre': fila.objeto.traducido('nombre'),
            'descripcion': fila.objeto.traducido('descripcion'),
            'icono': fila.objeto.icono or '🎒',
            'capitulo_numero': fila.objeto.capitulo_obtencion.numero,
            'capitulo_titulo': fila.objeto.capitulo_obtencion.traducido('titulo'),
            'obtenido_en': fila.obtenido_en,
            'usado_en': fila.usado_en,
        }
        (usados if fila.usado else objetos).append(datos)

    return objetos, usados


# --------------------------------------------------------------------------- #
# Entradas para el juego
# --------------------------------------------------------------------------- #
#
# Las dos funciones de abajo son las que usa el guion de Ren'Py a través de la
# API, con coger() y gastar() (script.rpy): dan o gastan el objeto en el
# momento exacto de la escena, en vez de esperar a deducirlo del capítulo.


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
    # Los objetos por capítulo se entregan al sincronizar, y eso sólo pasa al
    # abrir la página del inventario. Si el jugador no la ha abierto, el
    # objeto aún no tiene fila y el juego no podría gastarlo: por eso se
    # sincroniza antes.
    sincronizar_inventario(usuario)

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
