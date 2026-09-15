from django.contrib.auth.models import User
from django.db import models


def ruta_snapshot(instancia, nombre_original):
    """Cada usuario tiene un único fichero de progreso dentro de MEDIA_ROOT."""
    return f"saves/{instancia.usuario_id}/partida.json"


class PartidaUsuario(models.Model):
    """Instantánea del directorio de guardado de Ren'Py asociada a una cuenta.

    El navegador manda el contenido de ~/.renpy/<save_directory> serializado como
    JSON (nombre de fichero + datos en base64) y aquí se almacena tal cual en
    MEDIA_ROOT, de forma que la base de datos sólo guarda los metadatos.
    """

    usuario = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='partida'
    )
    archivo_save = models.FileField(
        upload_to=ruta_snapshot, blank=True, null=True
    )
    # Se incrementa en cada autoguardado aceptado: sirve para que el cliente
    # detecte que otra pestaña ha escrito por encima de su progreso.
    version = models.PositiveIntegerField(default=0)
    num_archivos = models.PositiveIntegerField(default=0)
    tamano_bytes = models.PositiveIntegerField(default=0)
    ultima_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'partida de usuario'
        verbose_name_plural = 'partidas de usuario'

    def __str__(self):
        return f"Partida de {self.usuario.username} (v{self.version})"

    @property
    def tiene_progreso(self):
        return bool(self.archivo_save) and self.num_archivos > 0

    def borrar_progreso(self):
        """Elimina la instantánea del disco y deja la partida a cero."""
        if self.archivo_save:
            self.archivo_save.delete(save=False)
        self.archivo_save = None
        self.num_archivos = 0
        self.tamano_bytes = 0
        self.version += 1
        self.save()
