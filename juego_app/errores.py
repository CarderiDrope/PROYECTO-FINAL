"""Páginas de error de la web, con el aspecto de La Botica.

Django las usa en lugar de las suyas gracias a handler404, handler400,
handler403 y handler500 (core_web/urls.py), pero SÓLO con DEBUG = False: en
desarrollo, Django enseña su página de depuración. Para verlas mientras se
desarrolla están las rutas de prueba de juego_app/urls.py, que sólo existen
con DEBUG = True.

- 404 (la dirección no existe o está mal escrita): «404» en grande.
- 400, 403 y 500 (petición rota, sin permiso, fallo del servidor): «¡Ups!» en
  grande. También el formulario rechazado por CSRF (fallo_csrf).

Las dos van con la cabecera y el menú de siempre (base.html) y con el fondo
de la Biblioteca.
"""

import logging

from django.http import HttpResponseServerError
from django.shortcuts import render
from django.utils.translation import gettext_lazy

registro = logging.getLogger(__name__)

PLANTILLA = 'juego_app/error.html'

TEXTOS = {
    'no_encontrada': {
        'grande': '404',
        'titulo': gettext_lazy('Página no encontrada'),
        'mensaje': gettext_lazy('Esta página no existe: puede que el enlace esté roto o '
                                'que la dirección esté mal escrita. ¡Mejor regresa a la '
                                'web principal!'),
    },
    'ups': {
        'grande': gettext_lazy('¡Ups!'),
        'titulo': gettext_lazy('Algo ha salido mal'),
        'mensaje': gettext_lazy('Parece que has encontrado un camino inexplorado. '
                                '¡Mejor regresa a la web principal!'),
    },
}

# Por si la página bonita no se puede pintar (si el fallo del servidor es,
# por ejemplo, que no hay base de datos, la cabecera tampoco podría leer los
# PA): un mensaje sencillo, sin nada que pueda volver a fallar.
_RESERVA = ('<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">'
            '<title>La Botica</title></head><body style="font-family:Arial,sans-serif;'
            'background:#0d1f4a;color:#fff;text-align:center;padding:80px 20px">'
            '<h1 style="font-size:64px;margin:0;color:#ff9ed2">¡Ups!</h1>'
            '<p>Parece que has encontrado un camino inexplorado. '
            '¡Mejor regresa a la web principal!</p>'
            '<p><a href="/la-botica/" style="color:#ff9ed2">La Botica</a></p></body></html>')


def _pagina(request, clave, estado):
    return render(request, PLANTILLA, {'error': TEXTOS[clave], 'estado': estado}, status=estado)


def no_encontrada(request, exception=None):
    """404: la dirección no existe o está mal escrita."""
    return _pagina(request, 'no_encontrada', 404)


def peticion_incorrecta(request, exception=None):
    """400."""
    return _pagina(request, 'ups', 400)


def prohibida(request, exception=None):
    """403."""
    return _pagina(request, 'ups', 403)


def fallo_csrf(request, reason=''):
    """403 por CSRF: el formulario llegó sin su código de seguridad o con uno
    que no vale (por ejemplo, una página abierta hace mucho o un envío desde
    otra web). Django no usa handler403 para esto, sino CSRF_FAILURE_VIEW
    (core_web/settings.py), que apunta aquí para que salga la misma página
    que los demás errores en vez de la suya, sin estilos.
    """
    return _pagina(request, 'ups', 403)


def error_del_servidor(request):
    """500: algo ha fallado en el servidor."""
    try:
        return _pagina(request, 'ups', 500)
    except Exception:
        registro.exception('No se ha podido pintar la página de error 500')
        return HttpResponseServerError(_RESERVA)
