from django.db import models
from django.contrib.auth.models import User

class PartidaUsuario(models.Model):
    #Relacionamos cada partida con un usuario único:
    usuario = models.OneToOneField(User, on_delete=models.CASCADE)
    
    # Cambiamos el archivo por un campo de texto para el checkpoint
    checkpoint = models.CharField(max_length=100, default="inicio")
    ultima_actualizacion = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Partida de {self.usuario.username} - {self.checkpoint}"
