"""Datos que necesitan todas las plantillas, sin pasarlos vista por vista."""

import os

from django.conf import settings
from django.contrib.staticfiles import finders

from .puntos_accion import asegurar_recarga_diaria, estado

# Ficheros del juego a los que se les pone ?v= para que el navegador no sirva
# una copia vieja. Son los tres que cambian al trabajar:
#
#   - game.zip lleva dentro el guión compilado (todos los .rpyc), así que
#     cambia cada vez que se regenera la build.
#   - los dos guiones propios cambian cada vez que se tocan.
#
# No se incluyen renpy.data ni renpy.wasm: son el motor, sólo cambian al
# actualizar Ren'Py, y versionarlos obligaría a redescargar varios megas cada
# vez que se toca una línea del juego.
FICHEROS_VERSIONADOS = (
    'juego_vn/TFG_Videojuego-1.0-web/game.zip',
    'juego_app/js/sync_partida.js',
    'juego_app/js/puntos_accion.js',
)


def version_de_estaticos():
    """Un número que cambia en cuanto cambia cualquiera de esos ficheros.

    Es la fecha de modificación del más reciente, en segundos. Se calcula en
    cada petición porque es lo que permite olvidarse del asunto: regeneras la
    build, recargas, y el navegador se ve obligado a descargar el juego nuevo
    sin que nadie tenga que acordarse de subir un número a mano.

    Y hacía falta acordarse: es exactamente el fallo que hizo perder una tarde.
    Se regeneraba la build, se copiaban los ficheros, y el navegador seguía
    jugando al game.zip anterior porque Django lo sirve sin Cache-Control.
    Desde fuera no había forma de notarlo: el juego funcionaba, simplemente era
    el de antes.

    Tres llamadas a stat() por página es un coste despreciable al lado de eso.
    """
    marcas = [0]

    for relativa in FICHEROS_VERSIONADOS:
        absoluta = finders.find(relativa)
        if not absoluta:
            continue
        try:
            marcas.append(int(os.path.getmtime(absoluta)))
        except OSError:
            # El fichero ha desaparecido entre el find y el stat: se ignora,
            # que una página no debe caerse por esto.
            pass

    return str(max(marcas))


def _version():
    """En desarrollo se calcula sola; en producción manda settings.

    Con DEBUG=False los estáticos los sirve otro servidor (nginx, WhiteNoise...)
    con sus propias cabeceras de caché, y lo normal es fijar la versión en el
    despliegue en vez de ir mirando fechas de ficheros en cada petición.
    """
    if settings.DEBUG:
        return version_de_estaticos()
    return str(getattr(settings, 'VERSION_ESTATICOS', '1'))


def puntos_accion(request):
    """Mete el saldo de PA en el contexto de cualquier página.

    Aquí es también donde se hace la recarga diaria, y no en una señal de
    inicio de sesión, por un motivo práctico: la sesión de Django dura días,
    así que quien no cierra sesión no vuelve a "iniciarla" nunca y no le
    tocarían PA jamás. Conectarse a la web es abrir una página, y eso es
    exactamente lo que pasa por aquí.

    Es barato: una consulta por página, y escribe como mucho una vez al día.
    """
    if not request.user.is_authenticated:
        return {'version_estaticos': _version()}

    cartera, recargado = asegurar_recarga_diaria(request.user)

    return {
        'pa': estado(cartera),
        # "recargado" sólo es cierto en la primera página del día: es lo que
        # usa la cabecera para enseñar el aviso de los PA recién ingresados.
        'pa_recargado_ahora': recargado,
        'pa_editable': getattr(settings, 'PA_EDITABLE', False),
        'version_estaticos': _version(),
    }
