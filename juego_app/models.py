from django.db import models
from django.contrib.auth.models import User

class PartidaUsuario(models.Model):
    #Relacionamos cada partida con un usuario único:
    usuario = models.OneToOneField(User, on_delete=models.CASCADE)
    
    #Guardamos aquí el archivo de partida:
    archivo_guardado = models.FileField(upload_to='saves/', blank=True, null=True)
    
    #Para registrar cuándo fue la última que se guardó la partida:
    ultima_actualizacion = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Partida de {self.usuario.username}"
