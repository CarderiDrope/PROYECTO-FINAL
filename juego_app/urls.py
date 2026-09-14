from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    
    #Ruta protegida de nuestro juego
    path('', views.inicio_juego, name = 'inicio_juego'),
    
    #Rutas de login y logout
    path('accounts/login/', auth_views.LoginView.as_view(template_name='juego_app/login.html'), name='login'),
    path('accounts/logout/', auth_views.LogoutView.as_view(), name='logout'),
    
    #ruta de registro 
    path('registro/', views.registro_usuario, name='registro'),
    
    #Rutas para las APIs de guardado/carga:
    path('api/guardar/', views.guardar_partida, name='guardar_partida'),
    path('api/cargar/', views.cargar_partida, name = 'cargar_partida'),
]
