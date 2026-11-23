"""Formularios de la web. De momento, sólo los de la página de perfil."""

import datetime
import re
from io import BytesIO

from django import forms
from django.contrib.auth.forms import PasswordChangeForm
from django.core.files.base import ContentFile
from django.forms import inlineformset_factory
from django.utils import timezone
from django.utils.translation import gettext, gettext_lazy
from PIL import Image, ImageOps, UnidentifiedImageError

from .models import CancionLista, PerfilUsuario, RedSocial

# Nombre visible: letras (con acentos y ñ), cifras, espacios y unos pocos
# signos. Se deja fuera todo lo demás para que nadie se ponga de nombre algo
# que parezca una etiqueta HTML o una dirección.
NOMBRE_VISIBLE_VALIDO = re.compile(r"^[\w \-.'·]+$", re.UNICODE)

# Nadie vivo nació antes de esto; sirve para cazar un año mal tecleado.
ANO_MINIMO = 1900

MAX_REDES = 5

# --------------------------------------------------------------------------- #
# Foto de perfil
# --------------------------------------------------------------------------- #

# Lo que se acepta que suba el jugador. Es un tope generoso: la foto que se
# acaba guardando pesa muchísimo menos, porque se reduce antes de escribirla.
MAX_BYTES_FOTO = 5 * 1024 * 1024

# Lado de la foto ya recortada, en píxeles. 512 da de sobra para el avatar de
# 78 px de la tarjeta y deja margen si algún día se enseña más grande.
LADO_FOTO = 512

# Formatos de imagen que se dejan entrar. Se comprueba con lo que dice Pillow
# al abrir el fichero, no con la extensión ni con el Content-Type: los dos los
# pone el navegador y se pueden falsear sin esfuerzo.
FORMATOS_ACEPTADOS = ('JPEG', 'PNG', 'WEBP', 'GIF', 'BMP')

# Color con el que se rellenan las zonas transparentes al pasar a JPEG. Es el
# gris de las tarjetas de la web, para que un PNG con fondo transparente no
# aparezca con un cuadrado blanco encima del diseño oscuro.
FONDO_TRANSPARENCIA = (59, 59, 59)


def preparar_foto(subida):
    """Convierte la imagen que sube el jugador en un JPEG cuadrado de 512 px.

    Se hace aquí, al subirla, y no al mostrarla, por dos motivos: el disco
    guarda una sola versión pequeña en vez del original de varios megas, y el
    fichero que acaba en MEDIA_ROOT lo ha escrito Pillow de cero, así que no
    conserva nada del contenido original más allá de los píxeles (ni datos EXIF
    con la posición GPS de la foto, ni restos de otro formato colados dentro).

    Devuelve un ContentFile listo para asignárselo al campo del modelo, o lanza
    ValidationError con el motivo si la imagen no vale.

    Al campo del modelo le corresponde un forms.ImageField, que ya ha abierto
    el fichero con Pillow antes de llegar aquí y ha rechazado lo que no sea una
    imagen. Esta función vuelve a comprobarlo de todas formas (no cuesta nada y
    deja la función utilizable por sí sola), y sobre todo hace lo que aquella
    no hace: limitar los formatos y dejar la foto en el tamaño definitivo.
    """
    try:
        # Image.open es perezoso: no lee los píxeles hasta que se le pide algo.
        # verify() recorre el fichero entero para confirmar que está completo y
        # no es otra cosa con nombre de imagen, pero deja el objeto inservible,
        # así que después hay que volver a abrirlo desde el principio.
        subida.seek(0)
        Image.open(subida).verify()
        subida.seek(0)
        imagen = Image.open(subida)
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError):
        raise forms.ValidationError(gettext(
            'Ese archivo no es una imagen que se pueda leer. Prueba con un '
            'JPG, un PNG o un WEBP.'
        ))

    if imagen.format not in FORMATOS_ACEPTADOS:
        raise forms.ValidationError(
            gettext('Formato de imagen no admitido (%s). Usa JPG, PNG, WEBP o GIF.')
            % (imagen.format or gettext('desconocido'))
        )

    # Las fotos de móvil suelen venir tumbadas, con una etiqueta EXIF que dice
    # cómo hay que girarlas. Al escribir el JPEG esa etiqueta se pierde, así
    # que el giro se aplica ahora; si no, la foto saldría de lado.
    imagen = ImageOps.exif_transpose(imagen)

    # JPEG no entiende de transparencia ni de paletas, así que lo que traiga
    # canal alfa se pega sobre el gris de las tarjetas.
    if imagen.mode in ('RGBA', 'LA', 'P'):
        imagen = imagen.convert('RGBA')
        fondo = Image.new('RGB', imagen.size, FONDO_TRANSPARENCIA)
        fondo.paste(imagen, mask=imagen.split()[-1])
        imagen = fondo
    else:
        imagen = imagen.convert('RGB')

    # Recorte centrado a cuadrado y reducción de una sola vez. El avatar es
    # redondo por CSS, y sobre una imagen cuadrada eso sale un círculo; sobre
    # una apaisada saldría un óvalo aplastado.
    imagen = ImageOps.fit(imagen, (LADO_FOTO, LADO_FOTO),
                          method=Image.LANCZOS, centering=(0.5, 0.5))

    memoria = BytesIO()
    imagen.save(memoria, format='JPEG', quality=85, optimize=True)
    return ContentFile(memoria.getvalue(), name='foto.jpg')


class PerfilForm(forms.ModelForm):
    """Foto, nombre visible, cumpleaños y biografía."""

    # Casilla propia en vez del "Borrar" que trae ClearableFileInput de serie:
    # aquel se pinta como una casilla suelta con una etiqueta en inglés y la
    # ruta del fichero al lado, que no pega con el resto de la página.
    quitar_foto = forms.BooleanField(
        required=False, label=gettext_lazy('Quitar la foto actual')
    )

    class Meta:
        model = PerfilUsuario
        fields = ('foto', 'nombre_visible', 'fecha_nacimiento', 'biografia',
                  'lista_nombre', 'musica_de_fondo')
        widgets = {
            # accept sólo filtra lo que ofrece el diálogo de archivos del
            # sistema; lo que decide de verdad es preparar_foto(), que abre el
            # fichero y mira lo que hay dentro.
            'foto': forms.FileInput(attrs={
                'class': 'campo campo-foto',
                'accept': 'image/jpeg,image/png,image/webp,image/gif',
            }),
            # type="date" es lo que hace que el navegador saque su propio
            # calendario, sin traernos ninguna librería de fuera. A cambio
            # exige que el valor viaje en formato ISO, de ahí el format de
            # abajo: con la configuración en español Django lo escribiría como
            # 24/09/2026 y el campo aparecería vacío al volver a abrir la
            # página.
            'fecha_nacimiento': forms.DateInput(
                format='%Y-%m-%d',
                attrs={'type': 'date', 'class': 'campo'},
            ),
            'nombre_visible': forms.TextInput(attrs={
                'class': 'campo',
                'placeholder': gettext_lazy('Cómo quieres que te llamemos'),
                'autocomplete': 'nickname',
            }),
            'biografia': forms.Textarea(attrs={
                'class': 'campo',
                'rows': 5,
                'maxlength': 300,
                'placeholder': gettext_lazy('Cuéntanos algo sobre ti...'),
            }),
            'lista_nombre': forms.TextInput(attrs={
                'class': 'campo',
                'placeholder': PerfilUsuario.NOMBRE_LISTA_POR_DEFECTO,
                'maxlength': 40,
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # El calendario no deja elegir un día que aún no ha llegado. La
        # validación del servidor sigue estando (abajo): esto es una comodidad
        # del navegador, no una defensa.
        hoy = timezone.localdate()
        self.fields['fecha_nacimiento'].widget.attrs['max'] = hoy.isoformat()
        self.fields['fecha_nacimiento'].widget.attrs['min'] = (
            datetime.date(ANO_MINIMO, 1, 1).isoformat()
        )
        # Además del ISO que escribe el widget, se acepta el formato español
        # por si alguien teclea la fecha a mano en un navegador que no saque
        # el calendario.
        self.fields['fecha_nacimiento'].input_formats = ['%Y-%m-%d', '%d/%m/%Y']

        # Ningún campo es obligatorio: un perfil a medias es válido.
        for campo in self.fields.values():
            campo.required = False

    def clean_lista_nombre(self):
        return (self.cleaned_data.get('lista_nombre') or '').strip()

    def clean_nombre_visible(self):
        nombre = (self.cleaned_data.get('nombre_visible') or '').strip()
        if not nombre:
            # Vacío es correcto: el perfil enseñará el nombre de la cuenta.
            return ''
        if len(nombre) < 2:
            raise forms.ValidationError(gettext(
                'El nombre tiene que tener al menos dos caracteres.'
            ))
        if not NOMBRE_VISIBLE_VALIDO.match(nombre):
            raise forms.ValidationError(gettext(
                'Usa sólo letras, números, espacios, guiones o puntos.'
            ))
        return nombre

    def clean_fecha_nacimiento(self):
        fecha = self.cleaned_data.get('fecha_nacimiento')
        if fecha is None:
            return None
        if fecha > timezone.localdate():
            raise forms.ValidationError(gettext('Esa fecha todavía no ha llegado.'))
        if fecha.year < ANO_MINIMO:
            raise forms.ValidationError(
                gettext('Comprueba el año: tiene que ser de %d en adelante.') % ANO_MINIMO
            )
        return fecha

    def clean_foto(self):
        """Comprueba la imagen subida y la deja lista para guardar.

        Si no han elegido ningún fichero, cleaned_data['foto'] trae lo que ya
        estaba guardado (un FieldFile), no una subida nueva: en ese caso no hay
        nada que procesar y se devuelve tal cual para no volver a escribir en
        disco la misma foto en cada guardado.
        """
        subida = self.cleaned_data.get('foto')
        if not subida or not hasattr(subida, 'content_type'):
            return subida

        if subida.size > MAX_BYTES_FOTO:
            raise forms.ValidationError(
                gettext('La imagen pesa demasiado (máximo %d MB).')
                % (MAX_BYTES_FOTO // (1024 * 1024))
            )

        return preparar_foto(subida)

    def clean(self):
        datos = super().clean()
        # Marcar "quitar" y elegir un fichero a la vez es contradictorio. La
        # página no deja llegar hasta aquí en ese estado (el guion desmarca lo
        # uno al hacer lo otro), pero si llega, gana la foto nueva: elegir un
        # fichero es un gesto más deliberado que dejarse una casilla marcada.
        # No se devuelve error para no tumbar el guardado entero por algo que
        # tiene una interpretación evidente.
        #
        # Se mira self.files y no cleaned_data['foto']: ahí, cuando no se sube
        # nada, sigue estando la foto que ya había guardada, así que no
        # distinguiría "he elegido una nueva" de "ya tenía una".
        if datos.get('quitar_foto') and self.files.get('foto'):
            datos['quitar_foto'] = False
        return datos

    def save(self, commit=True):
        perfil = super().save(commit=False)
        if self.cleaned_data.get('quitar_foto'):
            perfil.borrar_foto()
        if commit:
            perfil.save()
        return perfil

    def clean_biografia(self):
        return (self.cleaned_data.get('biografia') or '').strip()


class RedSocialForm(forms.ModelForm):
    """Una fila de la lista de redes sociales."""

    class Meta:
        model = RedSocial
        fields = ('plataforma', 'identificador')
        widgets = {
            'plataforma': forms.Select(attrs={'class': 'campo campo-red'}),
            'identificador': forms.TextInput(attrs={
                'class': 'campo',
                'placeholder': gettext_lazy('tu_usuario'),
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Que las dos casillas sean opcionales por separado es lo que permite
        # dejar filas vacías en el formulario sin que el guardado falle; que no
        # se pueda rellenar sólo una de las dos lo controla clean().
        self.fields['plataforma'].required = False
        self.fields['identificador'].required = False
        self.fields['plataforma'].empty_label = 'Elige una red...'

    def clean_identificador(self):
        valor = (self.cleaned_data.get('identificador') or '').strip()
        if not valor:
            return ''
        # La arroba delante es como se escribe el nombre de usuario en casi
        # todas estas webs, pero no forma parte del enlace. Se quita aquí para
        # guardarlo siempre igual, se haya escrito como se haya escrito.
        if not valor.lower().startswith(('http://', 'https://')):
            valor = valor.lstrip('@')
        if ' ' in valor:
            raise forms.ValidationError(gettext('Un nombre de usuario no lleva espacios.'))
        return valor

    def clean(self):
        datos = super().clean()
        plataforma = datos.get('plataforma')
        identificador = datos.get('identificador')

        if identificador and not plataforma:
            self.add_error('plataforma', 'Elige a qué red pertenece.')
        elif plataforma and not identificador:
            self.add_error('identificador', 'Escribe tu usuario o el enlace.')
        elif plataforma == 'otra' and identificador and not (
                identificador.lower().startswith(('http://', 'https://'))):
            # En "Otra" no hay forma de saber de qué web se trata, así que un
            # nombre suelto no llevaría a ninguna parte.
            self.add_error(
                'identificador',
                'En "Otra" hace falta la dirección completa, empezando por '
                'https://'
            )

        return datos


class RedSocialFormSetBase(forms.BaseInlineFormSet):
    """Guarda las redes numerando las filas para conservar su orden.

    Sin esto, la lista se ordenaría por la clave primaria y una red añadida
    hoy iría siempre al final, aunque el jugador la hubiese colocado la
    primera.
    """

    def save_new(self, form, commit=True):
        form.instance.orden = self._posicion(form)
        return super().save_new(form, commit=commit)

    def save_existing(self, form, instance, commit=True):
        instance.orden = self._posicion(form)
        return super().save_existing(form, instance, commit=commit)

    @staticmethod
    def _posicion(form):
        """Número de la fila dentro del formulario (0, 1, 2...)."""
        try:
            return int(form.prefix.rsplit('-', 1)[-1])
        except (AttributeError, ValueError):
            return 0


# extra=1 deja siempre una fila en blanco al final para añadir una red más; el
# botón "Añadir otra red" de la página clona esa fila cuando hacen falta varias
# de golpe. validate_max corta por arriba para que nadie llene la página con
# cien enlaces.
RedesFormSet = inlineformset_factory(
    PerfilUsuario, RedSocial,
    form=RedSocialForm,
    formset=RedSocialFormSetBase,
    extra=1,
    can_delete=True,
    max_num=MAX_REDES,
    validate_max=True,
)


# --------------------------------------------------------------------------- #
# Lista de música del perfil
# --------------------------------------------------------------------------- #

# Las once letras de un vídeo de YouTube, en cualquiera de las formas en que
# se suele copiar el enlace: youtube.com/watch?v=, youtu.be/, /shorts/,
# /embed/, /live/ o music.youtube.com. También vale pegar el código suelto.
_VIDEO_ID = r'([A-Za-z0-9_-]{11})'
_ENLACES_YOUTUBE = [
    re.compile(r'^' + _VIDEO_ID + r'$'),
    re.compile(r'^(?:https?://)?(?:www\.|m\.|music\.)?youtube\.com/watch\?(?:.*&)?v=' + _VIDEO_ID + r'(?:[&#].*)?$'),
    re.compile(r'^(?:https?://)?(?:www\.|m\.)?youtube\.com/(?:shorts|embed|live)/' + _VIDEO_ID + r'(?:[?&#/].*)?$'),
    re.compile(r'^(?:https?://)?youtu\.be/' + _VIDEO_ID + r'(?:[?&#/].*)?$'),
]


_ENLACE_SOUNDCLOUD = re.compile(
    r'^https?://(?:www\.|m\.)?(?:soundcloud\.com|on\.soundcloud\.com)/\S+$',
    re.IGNORECASE,
)


def id_de_video_youtube(texto):
    """El identificador del vídeo, o None si el texto no es de YouTube."""
    texto = (texto or '').strip()
    for patron in _ENLACES_YOUTUBE:
        encontrado = patron.match(texto)
        if encontrado:
            return encontrado.group(1)
    return None


def origen_de_enlace(texto):
    """De dónde es un enlace de canción: (origen, video_id, url) o None.

    YouTube y SoundCloud tienen su propio reproductor; cualquier otra
    dirección http(s) se intentará tocar como audio. Sólo http y https: un
    "javascript:..." guardado aquí acabaría en el reproductor de la web.
    """
    from .models import CancionLista

    texto = (texto or '').strip()
    video_id = id_de_video_youtube(texto)
    if video_id:
        return CancionLista.YOUTUBE, video_id, ''
    if not re.match(r'^https?://[^\s/]+\.[^\s/]+', texto, re.IGNORECASE):
        return None
    if _ENLACE_SOUNDCLOUD.match(texto):
        return CancionLista.SOUNDCLOUD, '', texto
    return CancionLista.AUDIO, '', texto


class CancionForm(forms.Form):
    """Añadir una canción a la lista: el enlace (de YouTube, de SoundCloud o
    de un audio de cualquier web) y, si se quiere, el título con el que se
    verá."""

    enlace = forms.CharField(
        max_length=500,
        widget=forms.TextInput(attrs={
            'class': 'campo', 'placeholder': gettext_lazy('Enlace de la canción'),
            'autocomplete': 'off',
        }),
    )
    titulo = forms.CharField(
        max_length=100, required=False,
        widget=forms.TextInput(attrs={
            'class': 'campo', 'placeholder': gettext_lazy('Título (opcional)'),
            'autocomplete': 'off',
        }),
    )

    def clean_enlace(self):
        """Devuelve (origen, video_id, url)."""
        origen = origen_de_enlace(self.cleaned_data.get('enlace'))
        if not origen:
            raise forms.ValidationError(gettext(
                'Eso no parece un enlace. Copia la dirección entera, '
                'empezando por https://'
            ))
        return origen

    def clean_titulo(self):
        return (self.cleaned_data.get('titulo') or '').strip()


# --------------------------------------------------------------------------- #
# Cuenta: cambiar la contraseña y eliminar la cuenta (al pie del Perfil)
# --------------------------------------------------------------------------- #

class CambiarContrasenaForm(PasswordChangeForm):
    """El de Django (comprueba la actual y pasa los validadores de
    AUTH_PASSWORD_VALIDATORS a la nueva), con los textos y el aspecto de la
    web."""

    error_messages = {
        **PasswordChangeForm.error_messages,
        'password_incorrect': gettext_lazy('La contraseña actual no es correcta.'),
        'password_mismatch': gettext_lazy('Las dos contraseñas nuevas no coinciden.'),
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        textos = {
            'old_password': gettext_lazy('Contraseña actual'),
            'new_password1': gettext_lazy('Contraseña nueva'),
            'new_password2': gettext_lazy('Repite la contraseña nueva'),
        }
        for nombre, texto in textos.items():
            campo = self.fields[nombre]
            campo.label = texto
            campo.help_text = ''
            campo.widget.attrs.update({'class': 'campo', 'placeholder': texto})
        # Sin el foco automático de Django: el formulario va en una ventana
        # que está cerrada al cargar la página.
        self.fields['old_password'].widget.attrs.pop('autofocus', None)


class EliminarCuentaForm(forms.Form):
    """Eliminar la cuenta pide la contraseña: es lo único que no se puede
    deshacer, y así no basta con un clic despistado (o con un ordenador que
    alguien dejó con la sesión abierta)."""

    contrasena = forms.CharField(
        label=gettext_lazy('Tu contraseña'),
        strip=False,
        widget=forms.PasswordInput(attrs={
            'class': 'campo', 'placeholder': gettext_lazy('Tu contraseña'),
            'autocomplete': 'current-password',
        }),
    )

    def __init__(self, usuario, *args, **kwargs):
        self.usuario = usuario
        super().__init__(*args, **kwargs)

    def clean_contrasena(self):
        contrasena = self.cleaned_data['contrasena']
        if not self.usuario.check_password(contrasena):
            raise forms.ValidationError(gettext_lazy('La contraseña no es correcta.'))
        return contrasena
