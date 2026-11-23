"""
URL configuration for core_web project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('juego_app.urls')),
]

# Páginas de error con el aspecto de La Botica (ver juego_app/errores.py).
# Django sólo las usa con DEBUG = False.
handler400 = 'juego_app.errores.peticion_incorrecta'
handler403 = 'juego_app.errores.prohibida'
handler404 = 'juego_app.errores.no_encontrada'
handler500 = 'juego_app.errores.error_del_servidor'

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Sin DEBUG (lo normal en esta web, ver settings.py), runserver deja de
# servir los estáticos (estilos, imágenes, el juego) y las fotos subidas:
# esto lo sigue haciendo. En un despliegue con un servidor web delante
# (nginx...), sería ese servidor quien los sirviera.
else:
    from django.contrib.staticfiles.views import serve as servir_estatico
    from django.urls import re_path
    from django.views.static import serve as servir_media
    urlpatterns += [
        re_path(r'^static/(?P<path>.*)$', servir_estatico, {'insecure': True}),
        re_path(r'^media/(?P<path>.*)$', servir_media, {'document_root': settings.MEDIA_ROOT}),
    ]
