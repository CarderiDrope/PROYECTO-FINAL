from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.files.storage import FileSystemStorage
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import get_language, gettext, gettext_lazy

from .zodiaco import signo_de


class Traducible(models.Model):
    """Contenido que se ve en varios idiomas (capítulos, fichas, objetos...).

    El texto de cada campo es el español, el idioma de la web. Las
    traducciones van en "traducciones", por idioma y por campo:

        {"en": {"nombre": "The Coachman", "descripcion": "..."},
         "fr": {...}}

    Lo que falte en un idioma se ve en español. Se rellenan con la migración
    de datos 0047 (desde traducciones_contenido.json) y se pueden retocar a
    mano desde el panel de administración.
    """

    traducciones = models.JSONField(
        default=dict, blank=True,
        help_text='Por idioma y campo, p. ej. {"en": {"nombre": "..."}}. Lo '
                  'que falte se ve en español.',
    )

    class Meta:
        abstract = True

    def traducido(self, campo):
        """El campo en el idioma activo de la web (o en español)."""
        idioma = (get_language() or '').split('-')[0]
        valor = (self.traducciones or {}).get(idioma, {}).get(campo)
        if valor and idioma == 'sjn':
            # El élfico se guarda en letras latinas y se enseña en tengwar.
            from .tengwar import transcribir
            valor = transcribir(valor)
        return valor or getattr(self, campo)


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


def ruta_foto_perfil(instancia, nombre_original):
    """Cada usuario tiene una única foto, siempre con el mismo nombre.

    El nombre no depende del fichero que suba el jugador: el formulario
    convierte toda foto a JPEG antes de guardarla, así que la extensión es
    siempre la misma. Eso, junto a AlmacenSobrescribible, hace que cambiar de
    foto sustituya la anterior en el sitio en vez de ir dejando fotos viejas
    olvidadas en el disco.
    """
    return f"perfiles/{instancia.usuario_id}/foto.jpg"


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


def ruta_snapshot_libre(instancia, nombre_original):
    """El guardado de la repetición libre, separado del de la partida real."""
    return f"saves/{instancia.usuario_id}/libre.json"


class PartidaLibre(models.Model):
    """Guardado aparte para releer un capítulo sin tocar la partida real.

    La repetición libre existe para volver a un capítulo terminado y ver lo
    que uno se dejó: otra respuesta, otra rama. No es canon, así que no puede
    contaminar la línea temporal del jugador.

    De ahí que sea un modelo propio y no un campo más de PartidaUsuario. Las
    dos cosas guardan lo mismo (una instantánea del directorio de Ren'Py),
    pero significan cosas distintas:

    - PartidaUsuario es LA historia del jugador. Manda sobre el progreso,
      sobre los capítulos completados y sobre lo que se desbloquea.
    - Esto es un borrador. Se puede retomar tantas veces como haga falta, y
      al terminarlo o descartarlo desaparece sin dejar rastro.

    Separarlos hace imposible por construcción que una repetición libre pise
    la partida buena: son dos filas, dos ficheros y dos rutas distintas.
    """

    usuario = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='partida_libre'
    )
    # Qué capítulo se está releyendo. Empezar la repetición libre de otro
    # capítulo distinto sustituye a esta: sólo hay una en marcha a la vez, que
    # es lo que el jugador espera de algo que no es su partida.
    # Por nombre y no por la clase: Capitulo se define más abajo en este mismo
    # fichero. Es lo mismo que hace PartidaUsuario.capitulo_actual.
    capitulo = models.ForeignKey(
        'Capitulo', on_delete=models.PROTECT, related_name='+',
        verbose_name='capítulo que se está releyendo',
    )
    archivo_save = models.FileField(
        upload_to=ruta_snapshot_libre, storage=AlmacenSobrescribible(),
        blank=True, null=True
    )
    version = models.PositiveIntegerField(default=0)
    num_archivos = models.PositiveIntegerField(default=0)
    tamano_bytes = models.PositiveIntegerField(default=0)
    ultima_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'repetición libre'
        verbose_name_plural = 'repeticiones libres'

    def __str__(self):
        return "Repetición libre de %s (capítulo %d)" % (
            self.usuario.username, self.capitulo.numero)

    @property
    def tiene_progreso(self):
        return bool(self.archivo_save) and self.num_archivos > 0

    def borrar_progreso(self):
        """Deja la repetición a cero sin borrar la fila.

        Se usa al cambiar de capítulo: la repetición sigue existiendo, pero
        empieza de nuevo.
        """
        if self.archivo_save:
            self.archivo_save.delete(save=False)
        self.archivo_save = None
        self.num_archivos = 0
        self.tamano_bytes = 0
        self.version += 1
        self.save()


class Capitulo(Traducible):
    """Un capítulo de la historia. El catálogo es igual para todos los jugadores."""

    numero = models.PositiveIntegerField(unique=True)
    titulo = models.CharField(max_length=120)
    # Etiqueta del guion a la que salta Ren'Py, por ejemplo "capitulo_1".
    etiqueta_renpy = models.CharField(max_length=60)
    # A False sale como "Próximamente": permite dejarlo preparado sin abrirlo.
    publicado = models.BooleanField(default=False)
    # Lo que se lee debajo del título en el banner de la portada. Vacía, el
    # banner dice en qué punto está el jugador ("Es por donde te toca
    # seguir"...), como antes de que hubiera descripciones.
    descripcion = models.CharField('descripción', max_length=200, blank=True)

    class Meta:
        ordering = ['numero']
        verbose_name = 'capítulo'
        verbose_name_plural = 'capítulos'

    def __str__(self):
        return gettext('Capítulo %(numero)d: %(titulo)s') % {
            'numero': self.numero, 'titulo': self.traducido('titulo')}

    @property
    def titulo_traducido(self):
        return self.traducido('titulo')


class CapituloCompletado(models.Model):
    """Deja constancia de que una cuenta terminó un capítulo.

    No se borra al repetirlo: lo que el jugador ha visto es independiente de la
    única ranura de guardado que tiene la cuenta, que sí se sobrescribe.
    """

    usuario = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='capitulos_completados'
    )
    # PROTECT y no CASCADE: esto es progreso de los jugadores, y no puede
    # desaparecer como efecto secundario de tocar el catálogo. Con CASCADE,
    # borrar un capítulo borraba de golpe "quién lo ha terminado" de TODAS las
    # cuentas, sin avisar y sin vuelta atrás. Ahora Django se niega a borrar el
    # capítulo mientras alguien lo tenga completado, y dice por qué.
    capitulo = models.ForeignKey(Capitulo, on_delete=models.PROTECT)
    # auto_now, no auto_now_add: guarda la ÚLTIMA vez que se terminó, no la
    # primera. Es lo que permite saber cuál es el capítulo recién acabado
    # cuando el jugador repite uno viejo.
    completado_en = models.DateTimeField(auto_now=True)
    # Huella de la VERSIÓN del capítulo que este jugador llegó a ver.
    #
    # Comparándola con la que tiene el juego ahora mismo (FirmaCapitulo) se
    # sabe si el capítulo ha cambiado desde que lo jugó, y por tanto si hay
    # algo nuevo que merezca la pena avisarle.
    #
    # Vacía en los que se terminaron antes de que esto existiera. Una firma
    # vacía no se compara con nada: se adopta la actual en silencio, para no
    # avisar a todo el mundo de un cambio que nadie ha hecho.
    firma = models.CharField(max_length=64, blank=True, default='')

    class Meta:
        unique_together = ('usuario', 'capitulo')
        verbose_name = 'capítulo completado'
        verbose_name_plural = 'capítulos completados'

    def __str__(self):
        return "%s terminó el capítulo %d" % (self.usuario.username,
                                              self.capitulo.numero)


class Noticia(Traducible):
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


class PerfilUsuario(models.Model):
    """Ficha pública del jugador: cómo quiere que le llamen y qué cuenta de sí.

    Va aparte de PartidaUsuario a propósito. Aquella guarda el progreso, que es
    del juego y se reinicia; esto es de la persona y no se toca al empezar la
    historia de nuevo.

    Tampoco toca el User de Django: el username es con el que se inicia sesión
    y debe seguir siendo estable (es la clave de la cuenta y la que aparece en
    el admin). El nombre que se ve por la web es nombre_visible, que sí se
    puede cambiar las veces que haga falta.
    """

    usuario = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='perfil'
    )
    nombre_visible = models.CharField(
        'nombre de usuario', max_length=30, blank=True,
        help_text='El nombre con el que te verá la web. Si lo dejas vacío, se '
                  'usará el de tu cuenta.',
    )
    fecha_nacimiento = models.DateField(
        'cumpleaños', null=True, blank=True,
        help_text='Sólo se usa para calcular tu signo del zodiaco.',
    )
    biografia = models.TextField(
        'biografía', max_length=300, blank=True,
        help_text='Unas líneas sobre ti, como mucho 300 caracteres.',
    )
    foto = models.ImageField(
        'foto de perfil', upload_to=ruta_foto_perfil,
        storage=AlmacenSobrescribible(), blank=True, null=True,
        help_text='Se recorta en cuadrado y se reduce automáticamente.',
    )
    # La lista de música del perfil (las canciones van en CancionLista).
    lista_nombre = models.CharField(
        'nombre de la lista de música', max_length=40, blank=True,
        help_text='Si lo dejas vacío, se llama «Mi lista de música».',
    )
    musica_de_fondo = models.BooleanField(
        'música de fondo', default=False,
        help_text='Si la lista suena sola por la web (menos en el juego).',
    )
    actualizado_en = models.DateTimeField(auto_now=True)

    NOMBRE_LISTA_POR_DEFECTO = gettext_lazy('Mi lista de música')

    class Meta:
        verbose_name = 'perfil de usuario'
        verbose_name_plural = 'perfiles de usuario'

    def __str__(self):
        return f"Perfil de {self.usuario.username}"

    @property
    def nombre_para_mostrar(self):
        """El nombre visible si lo hay; si no, el de la cuenta.

        Así una cuenta recién creada ya tiene algo que enseñar sin que su
        dueño haya pasado por el formulario.
        """
        return self.nombre_visible or self.usuario.username

    @property
    def nombre_de_lista(self):
        """El nombre de la lista de música, o el de por defecto."""
        return self.lista_nombre or self.NOMBRE_LISTA_POR_DEFECTO

    def borrar_foto(self):
        """Quita la foto del disco y deja el perfil sin ella.

        No guarda el modelo: lo hace quien llama, que normalmente va a
        escribir más cambios en la misma pasada.
        """
        if self.foto:
            self.foto.delete(save=False)
        self.foto = None

    @property
    def signo(self):
        """Diccionario del signo del zodiaco, o None si no hay cumpleaños.

        Se calcula al vuelo en vez de guardarse en una columna: la fecha de
        nacimiento es el dato de verdad y el signo se deduce de ella siempre
        igual, así que guardarlo sólo daría ocasión de que los dos se
        contradijeran.
        """
        return signo_de(self.fecha_nacimiento)


class RedSocial(models.Model):
    """Una cuenta del jugador en otra web, enlazada desde su perfil.

    Es un modelo aparte y no un puñado de columnas en PerfilUsuario porque
    nadie usa las mismas redes: así cada jugador pone las suyas, en el orden
    que quiera, y añadir una plataforma nueva a la lista no obliga a migrar la
    tabla del perfil.
    """

    # La primera posición de cada par es lo que se guarda; la segunda, lo que
    # se lee en pantalla.
    PLATAFORMAS = [
        ('twitter', 'X (Twitter)'),
        ('instagram', 'Instagram'),
        ('tiktok', 'TikTok'),
        ('youtube', 'YouTube'),
        ('twitch', 'Twitch'),
        ('discord', 'Discord'),
        ('bluesky', 'Bluesky'),
        ('tumblr', 'Tumblr'),
        ('itchio', 'itch.io'),
        ('otra', gettext_lazy('Otra')),
    ]

    # Con qué se construye el enlace a partir del nombre de usuario. Discord y
    # "otra" no están: en Discord el nombre no lleva a ninguna página pública,
    # y en "otra" se pide la dirección entera porque no hay forma de adivinarla.
    BASE_ENLACE = {
        'twitter': 'https://x.com/',
        'instagram': 'https://www.instagram.com/',
        'tiktok': 'https://www.tiktok.com/@',
        'youtube': 'https://www.youtube.com/@',
        'twitch': 'https://www.twitch.tv/',
        'bluesky': 'https://bsky.app/profile/',
        'tumblr': 'https://www.tumblr.com/',
        'itchio': 'https://itch.io/profile/',
    }

    perfil = models.ForeignKey(
        PerfilUsuario, on_delete=models.CASCADE, related_name='redes'
    )
    plataforma = models.CharField(
        'red social', max_length=20, choices=PLATAFORMAS
    )
    identificador = models.CharField(
        'usuario o enlace', max_length=120,
        help_text='Tu nombre de usuario en esa red, o la dirección completa.',
    )
    # Se rellena al guardar con la posición de la fila en el formulario, para
    # que la lista salga siempre en el mismo orden que dejó el jugador.
    orden = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['orden', 'pk']
        verbose_name = 'red social'
        verbose_name_plural = 'redes sociales'

    def __str__(self):
        return f"{self.get_plataforma_display()}: {self.identificador}"

    @property
    def enlace(self):
        """Dirección a la que apunta la red, o cadena vacía si no hay ninguna.

        La plantilla la usa para decidir si pinta un enlace o texto suelto: en
        Discord no hay página a la que ir, así que el nombre se queda como
        texto para poder copiarlo.
        """
        valor = self.identificador.strip()

        # Si ya han pegado una dirección entera, se respeta tal cual. Sólo se
        # aceptan http y https: un "javascript:..." metido aquí se ejecutaría
        # en el navegador de quien mirase el perfil.
        if valor.lower().startswith(('http://', 'https://')):
            return valor
        if '://' in valor:
            return ''

        base = self.BASE_ENLACE.get(self.plataforma)
        if not base:
            return ''
        return base + valor.lstrip('@')


class CancionLista(models.Model):
    """Una canción de la lista de música del perfil.

    Puede venir de tres sitios, cada uno con su forma de sonar:

    - YouTube: se guarda sólo el identificador del vídeo (las 11 letras de
      después de "v="), y con él se montan el reproductor y el enlace, así da
      igual en cuál de sus formas (youtu.be, watch?v=, shorts...) se pegara.
    - SoundCloud: suena con su reproductor oficial a partir del enlace.
    - Cualquier otro enlace: se intenta reproducir tal cual como audio (un
      .mp3, .ogg, una emisora de radio...). Si el navegador no puede, la
      comprobación del Perfil la marca como que no se puede oír.
    """

    MAXIMO_POR_LISTA = 20

    YOUTUBE = 'youtube'
    SOUNDCLOUD = 'soundcloud'
    AUDIO = 'audio'
    ORIGENES = [
        (YOUTUBE, 'YouTube'),
        (SOUNDCLOUD, 'SoundCloud'),
        (AUDIO, gettext_lazy('Enlace de audio')),
    ]

    perfil = models.ForeignKey(
        PerfilUsuario, on_delete=models.CASCADE, related_name='canciones'
    )
    origen = models.CharField(max_length=12, choices=ORIGENES, default=YOUTUBE)
    video_id = models.CharField('vídeo de YouTube', max_length=11, blank=True)
    # El enlace tal cual, para SoundCloud y los de audio (en YouTube basta
    # con video_id).
    url = models.URLField('enlace', max_length=500, blank=True)
    # Opcional: si el jugador no lo escribe, el reproductor lo rellena con el
    # título del vídeo la primera vez que suena.
    titulo = models.CharField('título', max_length=100, blank=True)
    orden = models.PositiveIntegerField(default=0)
    # Si se puede oír desde esta web. Muchas discográficas no dejan que sus
    # vídeos suenen fuera de YouTube, y un enlace cualquiera puede no ser un
    # audio: sólo se sabe probándolo en el navegador, y lo hace el Perfil
    # nada más añadirla (None = todavía sin probar).
    reproducible = models.BooleanField('se puede oír', null=True, blank=True)

    class Meta:
        ordering = ['orden', 'pk']
        verbose_name = 'canción de la lista'
        verbose_name_plural = 'canciones de la lista'

    def __str__(self):
        return self.titulo_para_mostrar

    @property
    def titulo_para_mostrar(self):
        if self.titulo:
            return self.titulo
        if self.origen == self.YOUTUBE:
            return gettext('Vídeo de YouTube')
        if self.origen == self.SOUNDCLOUD:
            return gettext('Canción de SoundCloud')
        # Un audio suelto: el nombre del fichero, si lo tiene.
        from urllib.parse import unquote, urlparse
        nombre = unquote(urlparse(self.url).path.rstrip('/').rsplit('/', 1)[-1])
        return nombre[:100] or gettext('Enlace de audio')

    @property
    def enlace(self):
        if self.origen == self.YOUTUBE:
            return 'https://www.youtube.com/watch?v=' + self.video_id
        return self.url

    def para_reproductor(self):
        """Lo que necesita el reproductor de la web para tocarla."""
        return {
            'pk': self.pk,
            'origen': self.origen,
            'id': self.video_id,
            'url': self.enlace,
            'titulo': self.titulo,
        }


class EntradaBiblioteca(Traducible):
    """Una ficha de la biblioteca: un lugar, un personaje o un archivo.

    El catálogo es igual para todos los jugadores, como el de capítulos. Lo que
    cambia de una cuenta a otra es cuáles están descubiertas, y eso no se
    guarda aquí: se deduce de por dónde va cada jugador (ver biblioteca.py).
    Así, añadir una ficha nueva no obliga a tocar el progreso de nadie, y quien
    ya había pasado por ese capítulo la ve aparecer descubierta.
    """

    LUGAR = 'lugar'
    PERSONAJE = 'personaje'
    ARCHIVO = 'archivo'

    CATEGORIAS = [
        (LUGAR, 'Lugar'),
        (PERSONAJE, 'Personaje'),
        (ARCHIVO, 'Archivo'),
    ]

    categoria = models.CharField(
        'apartado', max_length=20, choices=CATEGORIAS
    )
    nombre = models.CharField(max_length=120)
    descripcion = models.TextField(
        'descripción',
        help_text='Lo que se lee en la ficha una vez descubierta. Se puede '
                  'poner **texto** para que salga en negrita.',
    )
    # En qué capítulo aparece. Es lo que decide cuándo se desbloquea: el
    # jugador la ve en cuanto llega a ese capítulo.
    # PROTECT: las fichas son contenido escrito a mano, y perderlas en
    # cascada al borrar un capítulo es exactamente lo que pasó una vez. Si de
    # verdad hay que borrar el capítulo, primero se borran o se reasignan sus
    # fichas, que es una decisión consciente.
    capitulo = models.ForeignKey(
        Capitulo, on_delete=models.PROTECT, related_name='entradas_biblioteca',
        verbose_name='capítulo en el que aparece',
    )
    orden = models.PositiveIntegerField(
        default=0,
        help_text='Para colocarlas dentro del apartado. A igual número, '
                  'mandan el capítulo y el nombre.',
    )
    publicada = models.BooleanField(
        default=True,
        help_text='Desmárcalo para dejarla escrita sin que se vea todavía.',
    )
    # Con clave, la ficha no se desbloquea al llegar al capítulo, sino en una
    # escena concreta: cuando el guion llama a descubrir("<clave>") (ver
    # script.rpy). Sin clave, sigue la regla de siempre. null y no "" para que
    # unique deje tener muchas fichas sin clave.
    clave = models.SlugField(
        max_length=60, unique=True, null=True, blank=True,
        help_text='Déjalo vacío para que se desbloquee al llegar al capítulo. '
                  'Con clave, se desbloquea cuando el juego llama a '
                  'descubrir("clave") en una escena concreta.',
    )

    class Meta:
        ordering = ['orden', 'capitulo__numero', 'nombre']
        # Dos fichas del mismo apartado no pueden llamarse igual: sería
        # imposible distinguirlas en la lista.
        unique_together = ('categoria', 'nombre')
        verbose_name = 'entrada de biblioteca'
        verbose_name_plural = 'entradas de biblioteca'

    def __str__(self):
        return "%s: %s" % (self.get_categoria_display(), self.nombre)


class EtapaEntrada(Traducible):
    """Una actualización de una ficha, que se destapa más adelante.

    Una ficha puede cambiar a medida que avanza la historia: de un personaje
    se sabe poco al conocerlo, y su ficha se completa cuando se descubre quién
    es. Cada etapa tiene su propia clave y su capítulo, y se destapa igual que
    una ficha, con descubrir("<clave>") en la escena correspondiente.

    Al destaparse, su descripción SUSTITUYE a la que se veía (no se añade), y
    si tiene nombre, también cambia el nombre de la ficha. Si una ficha tiene
    varias etapas destapadas, manda la más avanzada (capítulo y orden).
    """

    # CASCADE: una etapa es parte de su ficha y no tiene sentido sin ella. Lo
    # que protege el progreso es EtapaDescubierta, que sí usa PROTECT.
    entrada = models.ForeignKey(
        EntradaBiblioteca, on_delete=models.CASCADE, related_name='etapas',
        verbose_name='ficha',
    )
    clave = models.SlugField(
        max_length=60, unique=True,
        help_text='La que usa el guion: descubrir("clave"). No puede '
                  'coincidir con la clave de ninguna ficha.',
    )
    capitulo = models.ForeignKey(
        Capitulo, on_delete=models.PROTECT, related_name='etapas_biblioteca',
        verbose_name='capítulo en el que se descubre',
    )
    orden = models.PositiveIntegerField(
        default=0,
        help_text='Si hay varias etapas en el mismo capítulo, la de número '
                  'más alto es la más avanzada.',
    )
    nombre = models.CharField(
        max_length=120, blank=True,
        help_text='Vacío para que la ficha conserve su nombre.',
    )
    descripcion = models.TextField(
        'descripción',
        help_text='Sustituye a la descripción anterior. Se puede poner '
                  '**texto** para que salga en negrita.',
    )

    class Meta:
        ordering = ['capitulo__numero', 'orden']
        verbose_name = 'etapa de una ficha'
        verbose_name_plural = 'etapas de las fichas'

    def __str__(self):
        return "%s (%s)" % (self.entrada.nombre, self.clave)

    def clean(self):
        # descubrir("clave") busca primero entre las fichas y luego entre las
        # etapas: si una etapa repitiese la clave de una ficha, nunca se
        # llegaría a destapar.
        if EntradaBiblioteca.objects.filter(clave=self.clave).exists():
            raise ValidationError(
                {'clave': 'Ya hay una ficha con esta clave.'})


class EtapaDescubierta(models.Model):
    """Una etapa de ficha que el juego ha dado por descubierta.

    Funciona igual que EntradaDescubierta: queda apuntada al pasar por la
    escena, y repetir su capítulo (o uno anterior) desde cero la borra.
    """

    usuario = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='etapas_descubiertas'
    )
    etapa = models.ForeignKey(
        EtapaEntrada, on_delete=models.PROTECT, related_name='descubrimientos'
    )
    descubierta_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('usuario', 'etapa')
        verbose_name = 'etapa descubierta'
        verbose_name_plural = 'etapas descubiertas'

    def __str__(self):
        return "%s: %s" % (self.usuario, self.etapa)


class EntradaDescubierta(models.Model):
    """Una ficha de la biblioteca que el juego ha dado por descubierta.

    Sólo hace falta para las fichas con clave, las que se desbloquean en una
    escena concreta y no al llegar al capítulo: de ésas no se puede deducir
    nada de por dónde va el jugador, así que el juego avisa al pasar por la
    escena y aquí queda apuntado.

    Como el inventario, esto manda por encima del guardado de Ren'Py: perder
    la partida no la vuelve a tapar. Lo único que la tapa es repetir su
    capítulo (o uno anterior) desde cero: ver olvidar_desde_capitulo en
    biblioteca.py. Y unique_together impide apuntarla dos veces.
    """

    usuario = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='entradas_descubiertas'
    )
    # PROTECT, como en el inventario: es progreso de los jugadores, y retirar
    # una ficha del catálogo no debe borrarlo sin que nadie se entere.
    entrada = models.ForeignKey(
        EntradaBiblioteca, on_delete=models.PROTECT, related_name='descubrimientos'
    )
    descubierta_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('usuario', 'entrada')
        verbose_name = 'entrada descubierta'
        verbose_name_plural = 'entradas descubiertas'

    def __str__(self):
        return "%s: %s" % (self.usuario, self.entrada)


class DecisionAprecio(models.Model):
    """Una decisión del jugador que ha cambiado lo que le aprecia un personaje.

    Es lo que alimenta el Love-o-metro de las fichas de personajes de la
    biblioteca: lo que marca cada personaje es la suma de los puntos de sus
    decisiones (+5, -5...). Puede quedar por debajo de cero.

    Se guarda la decisión y no un total, por dos motivos:

    - Pasar dos veces por la misma decisión no suma dos veces: "decision" es
      única por jugador, y la segunda vez sólo cambia los puntos (por si
      eligió otra respuesta).
    - Repetir un capítulo desde cero borra lo decidido en él y en los
      siguientes, como pasa con las fichas y el inventario (ver
      olvidar_desde_capitulo en biblioteca.py), y para eso hay que saber en
      qué capítulo se tomó cada una.

    En una relectura libre no se apunta nada: no es canon.
    """

    usuario = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='decisiones_aprecio'
    )
    # La clave de la ficha del personaje en la biblioteca ("tio_glen").
    personaje = models.CharField(max_length=60)
    # Qué decisión es ("glen_cuarto"): la pone el guion del juego.
    decision = models.CharField('decisión', max_length=60)
    puntos = models.IntegerField()
    capitulo = models.ForeignKey(
        'Capitulo', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='+',
    )
    tomada_en = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('usuario', 'decision')
        verbose_name = 'decisión de aprecio'
        verbose_name_plural = 'decisiones de aprecio (Love-o-metro)'

    def __str__(self):
        return "%s: %s %+d (%s)" % (self.usuario, self.personaje, self.puntos, self.decision)


class Objeto(Traducible):
    """Un objeto que el jugador puede llevar encima. El catálogo es común.

    Como el de capítulos y el de la biblioteca: describe qué objetos existen,
    no quién los tiene. Lo que tiene cada cuenta vive en ObjetoDeUsuario.
    """

    # Identificador estable con el que el guion de Ren'Py pide el objeto
    # ("llave_oxidada"). Se usa el nombre para leerlo y la clave para
    # referirse a él desde el juego, de forma que cambiar el nombre visible no
    # rompa nada.
    clave = models.SlugField(max_length=60, unique=True)
    nombre = models.CharField(max_length=120)
    descripcion = models.TextField(
        'descripción',
        help_text='Lo que se lee en la ficha del objeto.',
    )
    icono = models.CharField(
        max_length=8, blank=True,
        help_text='Un emoji para la lista. Opcional.',
    )
    # Dónde se coge. Es lo que hace que aparezca al llegar ahí.
    # PROTECT, por lo mismo que las fichas de la biblioteca: es contenido, y
    # además borrar un objeto se llevaría por delante los que tuvieran los
    # jugadores en el inventario.
    capitulo_obtencion = models.ForeignKey(
        Capitulo, on_delete=models.PROTECT, related_name='objetos_que_aparecen',
        verbose_name='capítulo en el que se consigue',
    )
    # Dónde se gasta, si es que se gasta. En blanco, el objeto se queda para
    # siempre: no todos los objetos son de un solo uso.
    capitulo_uso = models.ForeignKey(
        Capitulo, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='objetos_que_se_usan',
        verbose_name='capítulo en el que se usa',
        help_text='Déjalo vacío si el objeto no se gasta.',
    )
    # Sin marcar, el objeto aparece en cuanto el jugador llega a su capítulo.
    # Marcado, sólo cuando el guion llama a coger("<clave>") en la escena en
    # que se lo dan (ver script.rpy).
    en_escena = models.BooleanField(
        'se coge en una escena', default=False,
        help_text='Márcalo si el objeto no se tiene desde el principio del '
                  'capítulo, sino desde una escena concreta en la que el '
                  'juego llama a coger("clave").',
    )
    orden = models.PositiveIntegerField(default=0)
    publicado = models.BooleanField(
        default=True,
        help_text='Desmárcalo para dejarlo preparado sin que se pueda coger.',
    )

    class Meta:
        ordering = ['orden', 'capitulo_obtencion__numero', 'nombre']
        verbose_name = 'objeto'
        verbose_name_plural = 'objetos'

    def __str__(self):
        return self.nombre


class ObjetoDeUsuario(models.Model):
    """Qué objetos tiene una cuenta, y cuáles ya ha gastado.

    Esta tabla es la que manda sobre el inventario, por encima de la partida
    guardada de Ren'Py. Es lo que cumple las dos reglas del inventario:

    - Un objeto se coge UNA sola vez. La restricción unique_together lo
      garantiza a nivel de base de datos: por mucho que se repita el capítulo
      donde aparece, no puede haber una segunda fila, así que no se acumulan
      copias.

    - Un objeto perdido por un fallo vuelve al recargar. Como el que manda es
      el servidor y no el fichero de guardado del navegador, si la partida se
      corrompe o se pierde, el objeto sigue aquí y reaparece solo.

    Lo único que lo retira de la lista es haberlo usado, que es justo lo que
    marca el campo "usado".
    """

    usuario = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='objetos'
    )
    # PROTECT: igual que los capítulos completados, esto es de los jugadores.
    # Retirar un objeto del catálogo no debe vaciarle el inventario a nadie sin
    # que quien lo retira se entere.
    objeto = models.ForeignKey(
        Objeto, on_delete=models.PROTECT, related_name='en_inventarios'
    )
    obtenido_en = models.DateTimeField(auto_now_add=True)
    usado = models.BooleanField(default=False)
    usado_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        # La regla de "sólo una vez", escrita donde no se puede saltar: ni
        # repitiendo el capítulo, ni con dos pestañas a la vez.
        unique_together = ('usuario', 'objeto')
        ordering = ['objeto__orden', 'objeto__nombre']
        verbose_name = 'objeto de usuario'
        verbose_name_plural = 'objetos de usuario'

    def __str__(self):
        estado = 'usado' if self.usado else 'en el inventario'
        return "%s: %s (%s)" % (self.usuario.username, self.objeto.nombre, estado)

    def marcar_usado(self):
        """Gasta el objeto. No borra la fila, para que no se pueda recoger."""
        if self.usado:
            return
        self.usado = True
        self.usado_en = timezone.now()
        self.save(update_fields=['usado', 'usado_en'])


class PuntosAccion(models.Model):
    """Los PA (Puntos de Acción) que le quedan hoy a una cuenta.

    Son la moneda con la que se avanza en la historia: cada paso del juego
    cuesta 1 PA, y cuando el saldo llega a cero el juego deja de responder
    hasta el día siguiente. Es el mismo recurso que la "energía" de Eldarya o
    Corazón de Melón.

    El saldo lo lleva el servidor y no el navegador a propósito: si viviera en
    el fichero de guardado o en el almacenamiento local, bastaría con borrarlo
    para tener PA infinitos.
    """

    usuario = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='puntos_accion'
    )
    saldo = models.PositiveIntegerField(default=0)
    # Día natural de la última recarga. Es lo que impide que recargar la
    # página dé PA otra vez: mientras siga siendo la fecha de hoy, no se
    # vuelve a ingresar nada.
    ultima_recarga = models.DateField(null=True, blank=True)
    # Contadores informativos, para el panel de administración.
    total_recargado = models.PositiveIntegerField(default=0)
    total_gastado = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = 'puntos de acción'
        verbose_name_plural = 'puntos de acción'

    def __str__(self):
        return "%s: %d PA" % (self.usuario.username, self.saldo)

    @property
    def sin_puntos(self):
        return self.saldo <= 0


class PaquetePA(Traducible):
    """Un lote de PA a la venta en la tienda.

    OJO: la tienda es una maqueta. Aquí sólo se describe qué se ofrecería y a
    qué precio; no hay pasarela de pago, ni pedidos, ni forma de que una compra
    llegue a sumar PA a ninguna cuenta. Por eso este modelo no tiene ninguna
    relación con User: describe el catálogo, no lo que compra nadie.

    Si algún día hubiera compras de verdad, lo que haría falta es otro modelo
    (algo como CompraPA) con el usuario, el paquete, la fecha y el
    identificador de la transacción; esto se quedaría como está.
    """

    nombre = models.CharField(max_length=80)
    descripcion = models.CharField(
        'descripción', max_length=160, blank=True,
        help_text='Una línea de texto bajo el nombre. Opcional.',
    )
    icono = models.CharField(
        max_length=8, blank=True,
        help_text='Un emoji para la tarjeta. Opcional.',
    )
    cantidad_pa = models.PositiveIntegerField(
        'PA que entrega',
        validators=[MinValueValidator(1)],
    )
    precio = models.DecimalField(
        'precio en euros', max_digits=6, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    destacado = models.BooleanField(
        default=False,
        help_text='Lo resalta en la tienda, al estilo de "el más popular".',
    )
    orden = models.PositiveIntegerField(default=0)
    publicado = models.BooleanField(
        default=True,
        help_text='Desmárcalo para dejarlo preparado sin que se vea.',
    )

    class Meta:
        ordering = ['orden', 'precio']
        verbose_name = 'paquete de PA'
        verbose_name_plural = 'paquetes de PA'

    def __str__(self):
        return "%s (%d PA por %s €)" % (self.nombre, self.cantidad_pa,
                                        self.precio)

    @property
    def pa_por_euro(self):
        """Cuántos PA sale cada euro. Es lo que permite comparar paquetes."""
        if not self.precio:
            return 0
        return int(self.cantidad_pa / self.precio)


class BonificacionRehacer(models.Model):
    """Compensación en PA por haber tenido que rehacer un capítulo.

    Un guardado de Ren'Py apunta por dentro a las sentencias concretas por las
    que ha pasado la partida, así que cuando se toca un capítulo los guardados
    que iban por él dejan de servir y hay que empezarlo otra vez. No es culpa
    del jugador, así que se le abonan PA por las molestias.

    Esta tabla existe para que eso se pague UNA sola vez. La clave es la terna
    (cuenta, capítulo, firma): la firma es la huella de esa versión del
    capítulo, así que si más adelante se vuelve a tocar, la firma cambia, la
    terna es nueva y toca compensar otra vez. Lo que no se puede es cobrar dos
    veces por el mismo destrozo recargando la página.

    capitulo admite nulo porque los guardados anteriores a este sistema no
    dicen por qué capítulo iban; en ese caso se compensa igual, usando lo que
    la cuenta tuviera apuntado.
    """

    usuario = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='bonificaciones_rehacer'
    )
    capitulo = models.ForeignKey(
        'Capitulo', on_delete=models.PROTECT, null=True, blank=True,
        related_name='+',
    )
    # Huella de la versión del capítulo que se perdió. Cadena vacía para los
    # guardados antiguos que no la llevaban: unique_together no distingue
    # entre dos NULL, y eso dejaría cobrar la compensación tantas veces como
    # se quisiera.
    firma = models.CharField(max_length=64, blank=True, default='')
    puntos = models.PositiveIntegerField(default=0)
    concedida_en = models.DateTimeField(auto_now_add=True)
    # ¿Se le ha llegado a enseñar el cartel al jugador?
    #
    # Hace falta aparte de la fila: los PA se ingresan en cuanto el juego
    # detecta el problema, pero el jugador podría estar mirando otra cosa, o
    # cerrar la pestaña antes de que le dé tiempo a leer nada. Mientras esto
    # siga en False, el cartel vuelve a salir en cualquier página, así que el
    # aviso no se pierde por cambiar de sitio ni por recargar.
    avisada = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'bonificación por rehacer'
        verbose_name_plural = 'bonificaciones por rehacer'
        unique_together = ('usuario', 'capitulo', 'firma')
        ordering = ('-concedida_en',)

    def __str__(self):
        return "%s: +%d PA por el capítulo %s" % (
            self.usuario.username, self.puntos,
            self.capitulo.numero if self.capitulo else '?',
        )


class FirmaCapitulo(models.Model):
    """La huella que tiene AHORA MISMO cada capítulo en el juego.

    La calcula Ren'Py (ver firma_de_capitulo en TFG_Videojuego/game/guardado.rpy)
    y la manda al arrancar. Aquí se guarda una fila por capítulo, compartida
    por todas las cuentas: es una propiedad de la build, no de nadie.

    Sirve para contestar la única pregunta que importa: ¿ha cambiado este
    capítulo desde que fulano lo jugó? Se compara con la firma que quedó
    apuntada en su CapituloCompletado.
    """

    capitulo = models.OneToOneField(
        'Capitulo', on_delete=models.CASCADE, related_name='firma_actual'
    )
    firma = models.CharField(max_length=64)
    actualizada_en = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'firma de capítulo'
        verbose_name_plural = 'firmas de capítulos'

    def __str__(self):
        return "Capítulo %s: %s" % (self.capitulo.numero, self.firma[:12])


class AvisoCapituloCambiado(models.Model):
    """Aviso de que un capítulo YA TERMINADO ha cambiado.

    Es el hermano pequeño de BonificacionRehacer, y la diferencia es
    deliberada: aquí no se regala nada.

    Si el capítulo que has cambiado es el que el jugador tenía a medias, se le
    ha estropeado la partida y se le compensa. Pero si es uno que ya terminó,
    no ha perdido nada: su progreso sigue intacto y puede seguir hacia
    adelante. Lo único que pasa es que hay contenido nuevo que quizá quiera
    ver, y de eso se le avisa. Los PA llegan sólo si decide rejugarlo, que es
    cuando de verdad le cuesta tiempo.

    La terna (cuenta, capítulo, firma) hace que el aviso salga una vez por
    cada versión: si el capítulo se vuelve a tocar, vuelve a avisarse.
    """

    usuario = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='avisos_capitulo'
    )
    capitulo = models.ForeignKey(
        'Capitulo', on_delete=models.PROTECT, related_name='+'
    )
    # La firma NUEVA, la que el jugador todavía no ha visto.
    firma = models.CharField(max_length=64)
    vista = models.BooleanField(default=False)
    creada_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'aviso de capítulo cambiado'
        verbose_name_plural = 'avisos de capítulos cambiados'
        unique_together = ('usuario', 'capitulo', 'firma')
        ordering = ('-creada_en',)

    def __str__(self):
        return "%s: cambios en el capítulo %s" % (
            self.usuario.username, self.capitulo.numero)
