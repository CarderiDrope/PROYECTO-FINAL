"""Datos que necesitan todas las plantillas, sin pasarlos vista por vista."""

import os

from django.conf import settings
from django.contrib.staticfiles import finders

from .models import PerfilUsuario
from .puntos_accion import cartera_de, estado

# Ficheros del juego a los que se les pone ?v= para que el navegador no sirva
# una copia vieja. Son los cuatro que cambian al trabajar:
#
#   - game.zip lleva dentro el guión compilado (todos los .rpyc), así que
#     cambia cada vez que se regenera la build.
#   - index.html es la página que se abre dentro del iframe, y es el único
#     fichero de la build con parches propios: el ?v= de game.zip, la carga de
#     los dos guiones, el menú de partidas escondido y los estilos del lienzo.
#   - los dos guiones propios cambian cada vez que se tocan.
#
# El index.html de la build se quedó fuera de esta lista durante un tiempo, y
# costó una tarde entenderlo: se editaba, se recargaba con Ctrl+F5, y no pasaba
# nada. Y es que esa página NO la pide el navegador por su cuenta: la pide el
# iframe, por una URL que sólo cambia si cambia el ?v=. Si el número se queda
# igual, la URL se queda igual y el navegador sirve lo que ya tenía guardado.
# Recargar la página de fuera no obliga a revalidar lo de dentro.
#
# No se incluyen renpy.data ni renpy.wasm: son el motor, sólo cambian al
# actualizar Ren'Py, y versionarlos obligaría a redescargar varios megas cada
# vez que se toca una línea del juego.
FICHEROS_VERSIONADOS = (
    'juego_vn/TFG_Videojuego-1.0-web/game.zip',
    'juego_vn/TFG_Videojuego-1.0-web/index.html',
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

    Sólo lo enseña: los PA del día ya no entran solos al abrir una página,
    sino al pulsar el regalo que sale junto al contador (ver la vista
    recoger_regalo). Aquí sólo se mira si ese regalo sigue pendiente.
    """
    if not request.user.is_authenticated:
        return {'version_estaticos': _version()}

    cartera = cartera_de(request.user)

    return {
        'pa': estado(cartera),
        'pa_editable': getattr(settings, 'PA_EDITABLE', False),
        'version_estaticos': _version(),
    }


def perfil_jugador(request):
    """Mete en todas las plantillas el nombre con el que llamar al jugador.

    Es el del Perfil (/perfil/), no el de la cuenta. El de la cuenta es la
    clave con la que se inicia sesión y no cambia nunca; éste se cambia cuando
    a su dueño le apetece, y es el que debe verse por la web.

    Va en su propio context processor, y no metido en el de los PA, porque son
    dos cosas sin relación, y mezclar ahí una consulta de perfiles sólo haría más difícil de entender qué
    hace cada uno.

    Se consulta sólo la columna que hace falta, y no se crea la ficha si no
    existe: pasearse por la web no tiene por qué darle un perfil a nadie. Quien
    todavía no lo haya rellenado se ve con el nombre de su cuenta, que es
    exactamente lo que hace PerfilUsuario.nombre_para_mostrar.
    """
    if not request.user.is_authenticated:
        return {}

    nombre = (PerfilUsuario.objects
              .filter(usuario=request.user)
              .values_list('nombre_visible', flat=True)
              .first())

    return {'nombre_jugador': nombre or request.user.username}


def aviso_bonificacion(request):
    """El cartel pendiente de enseñar, si lo hay.

    Va por aquí y no por la vista de /jugar/ porque el aviso tiene que poder
    salir en cualquier página: los PA se ingresan mientras el jugador está en
    el juego, pero puede cerrar la pestaña antes de leer nada, o volverse a la
    sección de capítulos. Mientras no lo cierre, el cartel le persigue.

    Se mira sólo el más reciente. Si por lo que fuera hubiera varios sin
    avisar, se enseñan de uno en uno: al cerrar el primero sale el siguiente.
    """
    usuario = getattr(request, 'user', None)

    if usuario is None or not usuario.is_authenticated:
        return {}

    from .models import BonificacionRehacer

    pendiente = (BonificacionRehacer.objects
                 .filter(usuario=usuario, avisada=False)
                 .select_related('capitulo')
                 .first())

    if pendiente is None:
        return {}

    return {
        'aviso_bonificacion': {
            'id': pendiente.pk,
            'puntos': pendiente.puntos,
            'capitulo': pendiente.capitulo.numero if pendiente.capitulo else None,
            'titulo_capitulo': (pendiente.capitulo.traducido('titulo')
                                if pendiente.capitulo else ''),
        }
    }


def aviso_capitulo_cambiado(request):
    """El aviso de que un capítulo YA TERMINADO ha cambiado.

    Es el aviso suave, sin PA: el jugador no ha perdido nada, su partida sigue
    donde estaba y puede ignorarlo para siempre. Sólo se le cuenta que hay
    algo nuevo por si le apetece volver.

    Nunca sale a la vez que el de la compensación. Si al jugador se le ha roto
    el capítulo que tenía a medias, eso es lo urgente y lo otro puede esperar a
    la siguiente página: dos ventanas seguidas es una de más.
    """
    usuario = getattr(request, 'user', None)

    if usuario is None or not usuario.is_authenticated:
        return {}

    from .models import AvisoCapituloCambiado, BonificacionRehacer

    hay_compensacion = (BonificacionRehacer.objects
                        .filter(usuario=usuario, avisada=False)
                        .exists())
    if hay_compensacion:
        return {}

    pendiente = (AvisoCapituloCambiado.objects
                 .filter(usuario=usuario, vista=False)
                 .select_related('capitulo')
                 .first())

    if pendiente is None:
        return {}

    return {
        'aviso_capitulo_cambiado': {
            'id': pendiente.pk,
            'capitulo': pendiente.capitulo.numero,
            'titulo_capitulo': pendiente.capitulo.traducido('titulo'),
        }
    }


# Páginas en las que no suena la lista de música del perfil: el juego tiene
# su propia banda sonora y las dos a la vez serían ruido.
PAGINAS_SIN_MUSICA = {'inicio_juego'}


def musica_de_fondo(request):
    """La lista de música del perfil, para el reproductor de base.html.

    En el Perfil el reproductor sale siempre que haya canciones, para poder
    escucharlas aunque la música de fondo esté apagada. En las demás páginas
    sólo si el jugador la ha encendido. En el juego, nunca.
    """
    usuario = getattr(request, 'user', None)
    if usuario is None or not usuario.is_authenticated:
        return {}

    coincidencia = getattr(request, 'resolver_match', None)
    pagina = coincidencia.url_name if coincidencia else None
    if pagina in PAGINAS_SIN_MUSICA:
        return {}

    ficha = (PerfilUsuario.objects
             .filter(usuario=usuario)
             .only('lista_nombre', 'musica_de_fondo')
             .first())
    if ficha is None or (not ficha.musica_de_fondo and pagina != 'perfil'):
        return {}

    canciones = [
        c.para_reproductor()
        # Las que no se pueden oír aquí no entran: sólo darían error.
        for c in ficha.canciones.exclude(reproducible=False)
    ]
    if not canciones:
        return {}

    return {
        'musica': {
            'nombre': ficha.nombre_de_lista,
            'canciones': canciones,
            # Si suena sola al entrar. En el Perfil con la música de fondo
            # apagada el reproductor está, pero esperando a que se pulse.
            'sola': ficha.musica_de_fondo,
        }
    }
