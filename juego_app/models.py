from django.contrib.auth.models import User
from django.core.files.storage import FileSystemStorage
from django.db import models
from django.utils import timezone


class AlmacenSobrescribible(FileSystemStorage):
    """Almacenamiento que sustituye el fichero en vez de duplicarlo.

    Django, por defecto, se niega a escribir encima de un fichero que ya
    existe: inventa otro nombre (partida_A1b2C3.json). Como aquí cada cuenta
    tiene una única instantánea y el modelo apunta a un solo fichero, esos
    nombres inventados quedaban huérfanos ocupando disco.

    La vista intentaba evitarlo borrando el fichero antes de guardar, pero en
    Windows eso no basta: un fichero recién borrado puede seguir figurando
    como existente unos instantes, y en ese hueco Django le ponía el sufijo
    igualmente. Y si el borrado fallaba del todo (PermissionError, por ejemplo
    con un antivirus leyendo el fichero recién escrito), la petición se caía
    con un error 500.

    Django 5.1 añadió la opción allow_overwrite justo para esto: abre el
    fichero que ya está y lo vacía, sin borrar ni renombrar nada de por medio.
    """

    def __init__(self, *args, **kwargs):
        kwargs.setdefault('allow_overwrite', True)
        super().__init__(*args, **kwargs)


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
        upload_to=ruta_snapshot, storage=AlmacenSobrescribible(),
        blank=True, null=True
    )
    # Se incrementa en cada autoguardado aceptado: sirve para que el cliente
    # detecte que otra pestaña ha escrito por encima de su progreso.
    version = models.PositiveIntegerField(default=0)
    num_archivos = models.PositiveIntegerField(default=0)
    tamano_bytes = models.PositiveIntegerField(default=0)
    ultima_actualizacion = models.DateTimeField(auto_now=True)
    # Capítulo que el jugador tiene entre manos. Se apunta al lanzarlo desde
    # la sección, no al terminarlo: así la lista refleja dónde está en cuanto
    # pulsa el botón, sin esperar a que llegue al final.
    capitulo_actual = models.ForeignKey(
        'Capitulo', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='+',
    )
    # ¿Ese capítulo está empezado y sin terminar? Se enciende al lanzarlo y se
    # apaga al completarlo. Hace falta aparte de capitulo_actual porque el
    # registro de capítulos completados no caduca: si el jugador repite uno
    # que ya había terminado, sigue constando como completado aunque en este
    # momento lo tenga a medias.
    capitulo_en_curso = models.BooleanField(default=False)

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


class Capitulo(models.Model):
    """Un capítulo de la historia. El catálogo es igual para todos los jugadores."""

    numero = models.PositiveIntegerField(unique=True)
    titulo = models.CharField(max_length=120)
    # Etiqueta del guion a la que salta Ren'Py, por ejemplo "capitulo_1".
    etiqueta_renpy = models.CharField(max_length=60)
    # A False sale como "Próximamente": permite dejarlo preparado sin abrirlo.
    publicado = models.BooleanField(default=False)

    class Meta:
        ordering = ['numero']
        verbose_name = 'capítulo'
        verbose_name_plural = 'capítulos'

    def __str__(self):
        return "Capítulo %d: %s" % (self.numero, self.titulo)


class CapituloCompletado(models.Model):
    """Deja constancia de que una cuenta terminó un capítulo.

    No se borra al repetirlo: lo que el jugador ha visto es independiente de la
    única ranura de guardado que tiene la cuenta, que sí se sobrescribe.
    """

    usuario = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='capitulos_completados'
    )
    capitulo = models.ForeignKey(Capitulo, on_delete=models.CASCADE)
    # auto_now, no auto_now_add: guarda la ÚLTIMA vez que se terminó, no la
    # primera. Es lo que permite saber cuál es el capítulo recién acabado
    # cuando el jugador repite uno viejo.
    completado_en = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('usuario', 'capitulo')
        verbose_name = 'capítulo completado'
        verbose_name_plural = 'capítulos completados'

    def __str__(self):
        return "%s terminó el capítulo %d" % (self.usuario.username,
                                              self.capitulo.numero)


class Noticia(models.Model):
    """Aviso para los jugadores, que se muestra en la portada.

    Se escribe desde el panel de administración: la idea es poder contar
    novedades (un capítulo nuevo, una corrección) sin tocar el código ni
    volver a desplegar nada.
    """

    titulo = models.CharField(max_length=140)
    cuerpo = models.TextField()
    fecha = models.DateTimeField(default=timezone.now)
    publicada = models.BooleanField(
        default=True,
        help_text='Desmárcalo para dejarla escrita sin que se vea todavía.',
    )
    destacada = models.BooleanField(
        default=False,
        help_text='Las destacadas salen primero y con el borde resaltado.',
    )

    class Meta:
        ordering = ['-destacada', '-fecha']
        verbose_name = 'noticia'
        verbose_name_plural = 'noticias'

    def __str__(self):
        return self.titulo
