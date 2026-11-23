from django.conf import settings
from django.contrib.auth import views as auth_views
from django.templatetags.static import static
from django.urls import path
from django.views.generic import RedirectView

from . import views

# Todas las páginas que ve el jugador cuelgan de /la-botica/: /la-botica/inicio/,
# /la-botica/login/, /la-botica/registro/... Las rutas de /api/ no, porque el
# jugador no las ve nunca y están escritas a mano en los guiones del juego
# (sync_partida.js, puntos_accion.js y el index.html de la build).
#
# En el resto del código las páginas se nombran siempre por su name
# ({% url 'perfil' %}, reverse('capitulos')...), así que cambiar aquí una
# dirección basta para que todo la siga. La única excepción es urlCapitulos
# en sync_partida.js, que lleva la de capítulos escrita.
WEB = 'la-botica/'

urlpatterns = [

    # La raíz y /la-botica/ a secas llevan a la portada, para que no fallen
    # los enlaces y marcadores de cuando la portada estaba en la raíz.
    path('', RedirectView.as_view(pattern_name='portada')),
    path(WEB, RedirectView.as_view(pattern_name='portada')),

    # Los navegadores piden /favicon.ico por su cuenta en las páginas que no
    # dicen cuál es su icono (por ejemplo el panel de administración). Sin
    # esto, esa petición daba 404 en la consola.
    path('favicon.ico', RedirectView.as_view(
        url=static('juego_app/img/favicon/favicon.ico'), permanent=True)),

    # Y las direcciones de antes de /la-botica/, a su página nueva, por si
    # alguien las tiene en marcadores o el navegador las autocompleta.
    *[path(vieja, RedirectView.as_view(pattern_name=nombre, query_string=True))
      for vieja, nombre in [
          ('accounts/login/', 'login'),
          ('accounts/logout/', 'logout'),
          ('registro/', 'registro'),
          ('jugar/', 'inicio_juego'),
          ('capitulos/', 'capitulos'),
          ('perfil/', 'perfil'),
          ('ayuda/', 'ayuda'),
          ('tienda/', 'tienda'),
          ('biblioteca/', 'biblioteca'),
          ('inventario/', 'inventario'),
      ]],

    # Portada: hace las veces de menú principal.
    path(WEB + 'inicio/', views.portada, name='portada'),

    # Ruta protegida de nuestro juego
    path(WEB + 'jugar/', views.inicio_juego, name='inicio_juego'),

    # Rutas de login y logout
    path(WEB + 'login/',
         auth_views.LoginView.as_view(template_name='juego_app/login.html'),
         name='login'),
    path(WEB + 'logout/', auth_views.LogoutView.as_view(), name='logout'),

    # Ruta de registro
    path(WEB + 'registro/', views.registro_usuario, name='registro'),
    # Los requisitos de la contraseña, comprobados mientras se escribe.
    path('api/registro/comprobar-contrasena/', views.comprobar_contrasena,
         name='comprobar_contrasena'),

    # API de sincronización de la partida con la cuenta del usuario
    path('api/partida/estado/', views.estado_partida, name='estado_partida'),
    path('api/partida/cargar/', views.cargar_partida, name='cargar_partida'),
    path('api/partida/guardar/', views.guardar_partida, name='guardar_partida'),
    path('api/partida/reiniciar/', views.reiniciar_partida,
         name='reiniciar_partida'),

    # Perfil del jugador
    # El selector de idioma (banderas). Fuera de /la-botica/ a propósito:
    # cambiar de idioma recarga la página entera.
    path('idioma/', views.cambiar_idioma, name='cambiar_idioma'),
    path(WEB + 'perfil/', views.perfil, name='perfil'),
    path(WEB + 'perfil/contrasena/', views.cambiar_contrasena, name='cambiar_contrasena'),
    path(WEB + 'perfil/eliminar-cuenta/', views.eliminar_cuenta, name='eliminar_cuenta'),
    path(WEB + 'perfil/musica/anadir/', views.anadir_cancion, name='anadir_cancion'),
    path(WEB + 'perfil/musica/<int:pk>/editar/', views.editar_cancion,
         name='editar_cancion'),
    path(WEB + 'perfil/musica/<int:pk>/quitar/', views.quitar_cancion,
         name='quitar_cancion'),
    path('api/musica/titulo/', views.titular_cancion, name='titular_cancion'),

    # Ayuda: preguntas frecuentes sobre la web
    path(WEB + 'ayuda/', views.ayuda, name='ayuda'),

    # Créditos (provisional: el contenido se hará más adelante)
    path(WEB + 'creditos/', views.creditos, name='creditos'),

    # Tienda de PA (maqueta: no se compra nada de verdad)
    path(WEB + 'tienda/', views.tienda, name='tienda'),

    # Biblioteca: lugares, personajes y archivos descubiertos
    path(WEB + 'biblioteca/', views.biblioteca, name='biblioteca'),
    path(WEB + 'biblioteca/<slug:slug>/', views.biblioteca_categoria,
         name='biblioteca_categoria'),

    # PA (Puntos de Acción)
    path('api/pa/estado/', views.estado_puntos, name='estado_puntos'),
    path('api/pa/gastar/', views.gastar_puntos, name='gastar_puntos'),
    # El regalo de cada día: los PA diarios entran al pulsarlo.
    path('api/pa/regalo/', views.recoger_regalo, name='recoger_regalo'),
    path('api/pa/establecer/', views.establecer_puntos,
         name='establecer_puntos'),
    # Compensación por tener que rehacer un capítulo que hemos tocado.
    path('api/pa/bonificacion-rehacer/', views.bonificacion_rehacer,
         name='bonificacion_rehacer'),
    path('api/pa/bonificacion-vista/', views.cerrar_aviso_bonificacion,
         name='cerrar_aviso_bonificacion'),
    # El juego informa de la version que tiene ahora cada capitulo, y la web
    # avisa de los que el jugador ya termino y han cambiado desde entonces.
    path('api/capitulos/firmas/', views.registrar_firmas_capitulos,
         name='registrar_firmas_capitulos'),
    path('api/capitulos/aviso-visto/', views.cerrar_aviso_capitulo,
         name='cerrar_aviso_capitulo'),

    # Fichas de la biblioteca que se descubren en una escena concreta
    path('api/biblioteca/aprecio/', views.apuntar_aprecio, name='apuntar_aprecio'),
    path('api/biblioteca/descubrir/', views.descubrir_en_biblioteca,
         name='descubrir_en_biblioteca'),

    # Inventario del jugador
    path(WEB + 'inventario/', views.inventario, name='inventario'),
    path('api/inventario/coger/', views.coger_objeto, name='coger_objeto'),
    path('api/inventario/gastar/', views.gastar_objeto,
         name='gastar_objeto'),

    # Repetición libre: releer un capítulo sin tocar la partida real
    path('api/partida/libre/terminar/', views.terminar_repeticion_libre,
         name='terminar_repeticion_libre'),
    path(WEB + 'capitulos/libre/descartar/', views.descartar_repeticion_libre,
         name='descartar_repeticion_libre'),

    # Sección de capítulos
    path(WEB + 'capitulos/', views.lista_capitulos, name='capitulos'),
    path('api/capitulos/completar/', views.completar_capitulo,
         name='completar_capitulo'),
]

# Para ver las páginas de error mientras se desarrolla (con DEBUG = True,
# Django enseña las suyas de depuración): /la-botica/pruebas/error/404/ y
# /la-botica/pruebas/error/500/. Con DEBUG = False no existen.
if settings.DEBUG:
    from . import errores
    urlpatterns += [
        path(WEB + 'pruebas/error/404/', errores.no_encontrada),
        path(WEB + 'pruebas/error/500/', errores.error_del_servidor),
    ]
