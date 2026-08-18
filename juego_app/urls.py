from django.urls import path
from .views import inicio_juego

urlpatterns = [
    path('', inicio_juego, name = 'inicio_juego')
]