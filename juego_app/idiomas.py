"""Idiomas de la web.

La web está en español y se puede cambiar a otros siete idiomas con el
selector de banderas de arriba a la derecha (_selector_idioma.html). Lo
elegido se guarda en una cookie (settings.LANGUAGE_COOKIE_NAME), así que vale
también antes de iniciar sesión.

A propósito NO se mira el idioma del navegador (la cabecera Accept-Language,
que es lo que haría el LocaleMiddleware de Django): la web es española, y
quien quiera otro idioma lo elige. Si no, alguien con el navegador en inglés
vería la web en inglés sin haberlo pedido, y sin entender por qué.

El élfico es el sindarin de Tolkien, con su código ISO 639-3, "sjn". Django
no lo conoce, así que aquí se le presenta (nombre, dirección de escritura...)
antes de usarlo.
"""

from django.conf import settings
from django.conf.locale import LANG_INFO
from django.utils import translation

LANG_INFO.setdefault('sjn', {
    'bidi': False,
    'code': 'sjn',
    'name': 'Sindarin',
    'name_local': 'Edhellen',
})

# Lo que el juego de Ren'Py llama a cada idioma (ver tl/ en el juego). El
# español no está: es el idioma original del guion (None en Ren'Py).
IDIOMAS_RENPY = {
    'en': 'english',
    'fr': 'french',
    'pt': 'portuguese',
    'de': 'german',
    'it': 'italian',
    'ja': 'japanese',
    'sjn': 'sindarin',
}


def codigos_disponibles():
    return [codigo for codigo, _ in settings.LANGUAGES]


def idioma_de_la_peticion(request):
    """El de la cookie si es uno de los nuestros; si no, el español."""
    elegido = request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME)
    if elegido in codigos_disponibles():
        return elegido
    return settings.LANGUAGE_CODE


class IdiomaElegidoMiddleware:
    """Activa en cada petición el idioma elegido con las banderas."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        idioma = idioma_de_la_peticion(request)
        translation.activate(idioma)
        request.LANGUAGE_CODE = idioma
        response = self.get_response(request)
        response.headers.setdefault('Content-Language', idioma)
        # La misma dirección sirve páginas en idiomas distintos según la
        # cookie: que ninguna caché se las cambie.
        from django.utils.cache import patch_vary_headers
        patch_vary_headers(response, ('Cookie',))
        translation.deactivate()
        return response


def _rotulo(codigo, nombre):
    """Lo que se lee junto a la bandera en el desplegable: el nombre del
    idioma, y el del élfico escrito en tengwar ("Edhellen" en sus letras)."""
    if codigo == 'sjn':
        from .tengwar import transcribir
        return transcribir(nombre.lower())
    return nombre


def idiomas_para_el_selector(request):
    """Context processor: el idioma actual y los demás, con sus banderas."""
    actual = getattr(request, 'LANGUAGE_CODE', settings.LANGUAGE_CODE)
    nombres = dict(settings.LANGUAGES)
    return {
        'idioma_actual': {'codigo': actual, 'nombre': nombres.get(actual, actual)},
        'otros_idiomas': [
            {'codigo': codigo, 'nombre': nombre, 'rotulo': _rotulo(codigo, nombre)}
            for codigo, nombre in settings.LANGUAGES if codigo != actual
        ],
        'idioma_renpy': IDIOMAS_RENPY.get(actual, ''),
    }
