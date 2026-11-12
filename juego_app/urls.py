from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [

    # Portada: hace las veces de menú principal.
    path('', views.portada, name='portada'),

    # Ruta protegida de nuestro juego
    path('jugar/', views.inicio_juego, name='inicio_juego'),

    # Rutas de login y logout
    path('accounts/login/',
         auth_views.LoginView.as_view(template_name='juego_app/login.html'),
         name='login'),
    path('accounts/logout/', auth_views.LogoutView.as_view(), name='logout'),

    # Ruta de registro
    path('registro/', views.registro_usuario, name='registro'),

    # API de sincronización de la partida con la cuenta del usuario
    path('api/partida/estado/', views.estado_partida, name='estado_partida'),
    path('api/partida/cargar/', views.cargar_partida, name='cargar_partida'),
    path('api/partida/guardar/', views.guardar_partida, name='guardar_partida'),
    path('api/partida/reiniciar/', views.reiniciar_partida,
         name='reiniciar_partida'),

    # Perfil del jugador
    path('perfil/', views.perfil, name='perfil'),

    # Ayuda: preguntas frecuentes sobre la web
    path('ayuda/', views.ayuda, name='ayuda'),

    # Tienda de PA (maqueta: no se compra nada de verdad)
    path('tienda/', views.tienda, name='tienda'),

    # Biblioteca: lugares, personajes y archivos descubiertos
    path('biblioteca/', views.biblioteca, name='biblioteca'),
    path('biblioteca/<slug:slug>/', views.biblioteca_categoria,
         name='biblioteca_categoria'),

    # PA (Puntos de Acción)
    path('api/pa/estado/', views.estado_puntos, name='estado_puntos'),
    path('api/pa/gastar/', views.gastar_puntos, name='gastar_puntos'),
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
    path('api/biblioteca/descubrir/', views.descubrir_en_biblioteca,
         name='descubrir_en_biblioteca'),

    # Inventario del jugador
    path('inventario/', views.inventario, name='inventario'),
    path('api/inventario/coger/', views.coger_objeto, name='coger_objeto'),
    path('api/inventario/gastar/', views.gastar_objeto,
         name='gastar_objeto'),

    # Repetición libre: releer un capítulo sin tocar la partida real
    path('api/partida/libre/terminar/', views.terminar_repeticion_libre,
         name='terminar_repeticion_libre'),
    path('capitulos/libre/descartar/', views.descartar_repeticion_libre,
         name='descartar_repeticion_libre'),

    # Sección de capítulos
    path('capitulos/', views.lista_capitulos, name='capitulos'),
    path('api/capitulos/completar/', views.completar_capitulo,
         name='completar_capitulo'),
]
