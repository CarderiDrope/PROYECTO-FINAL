import base64
import binascii
import io
import json
import re
import zipfile
from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.contrib.staticfiles import finders
from django.contrib.auth.password_validation import \
    get_default_password_validators
from django.core.exceptions import RequestDataTooBig, ValidationError
from django.core.files.base import ContentFile
from django.db import OperationalError, transaction
from django.http import Http404, JsonResponse, UnreadablePostError
from django.http.multipartparser import MultiPartParserError
from django.shortcuts import redirect, render
from django.templatetags.static import static
from django.utils.translation import gettext
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from .ayuda import sesiones_de_ayuda, total_de_preguntas
from .biblioteca import (apuntar_decision_de_aprecio, categoria_por_slug,
                         descubrir_entrada,
                         entradas_de_categoria, olvidar_desde_capitulo,
                         resumen_de_biblioteca)
from .capitulos import (capitulo_jugable, debe_ir_a_capitulos,
                        estado_de_capitulos, indice_del_capitulo_actual)
from .forms import (MAX_REDES, CambiarContrasenaForm, CancionForm,
                    EliminarCuentaForm, PerfilForm, RedesFormSet)
from .inventario import (entregar_objeto, inventario_en_rejilla,
                         usar_objeto)
from .inventario import olvidar_desde_capitulo as rebobinar_inventario
from .puntos_accion import (PA_BONIFICACION_REHACER, PA_DIARIOS, cartera_de,
                            recoger_regalo_diario)
from .puntos_accion import bonificar as bonificar_pa
from .puntos_accion import establecer as establecer_pa
from .puntos_accion import estado as estado_pa
from .puntos_accion import gastar as gastar_pa
from .tienda import catalogo
from .models import (AvisoCapituloCambiado, BonificacionRehacer, CancionLista,
                     Capitulo,
                     CapituloCompletado, FirmaCapitulo, PartidaLibre,
                     PartidaUsuario, PerfilUsuario)
from .zodiaco import SIGNOS

# --------------------------------------------------------------------------- #
# Reglas de validación de la instantánea de guardado
# --------------------------------------------------------------------------- #

# El navegador manda ficheros de dos sitios del almacenamiento de Ren'Py:
#
#   "saves"  -> ~/.renpy/<config.save_directory>: las ranuras (*.save) y el
#               fichero "persistent".
#   "tokens" -> ~/.renpy/tokens: únicamente security_keys.txt, la clave con la
#               que Ren'Py firma el "persistent". Sin ella, al abrir la cuenta
#               en otro navegador la firma no cuadraría y Ren'Py tiraría esos
#               datos en silencio.
#
# Cualquier otro nombre o ruta se rechaza: nunca se escribe en disco un nombre
# que venga del cliente sin pasar por aquí.
ZONAS_VALIDAS = ('saves', 'tokens')
NOMBRE_ARCHIVO_VALIDO = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$')
MAX_ARCHIVOS = 32
MAX_BYTES_ARCHIVO = 2 * 1024 * 1024       # 2 MB por ranura
MAX_BYTES_TOTAL = 8 * 1024 * 1024         # 8 MB por cuenta
MAX_BYTES_PETICION = 16 * 1024 * 1024     # margen para el base64 (~33% extra)

FORMATO_SNAPSHOT = 1


def _nombre_permitido(zona, nombre):
    if not NOMBRE_ARCHIVO_VALIDO.match(nombre or ''):
        return False
    if '..' in nombre:
        return False
    if zona == 'tokens':
        return nombre == 'security_keys.txt'
    return nombre == 'persistent' or (
        nombre.endswith('.save') and not nombre.startswith('_')
    )


def login_requerido_api(vista):
    """Como login_required, pero devuelve 401 JSON en vez de redirigir.

    El juego llama a estas rutas desde un iframe con fetch(); una redirección
    302 al formulario de login haría que el cliente recibiese HTML y creyese
    que el guardado ha ido bien.
    """

    @wraps(vista)
    def envoltorio(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse(
                {'ok': False, 'error': 'no_autenticado',
                 'mensaje': 'Debes iniciar sesión para sincronizar tu partida.'},
                status=401,
            )
        return vista(request, *args, **kwargs)

    return envoltorio


def _error(mensaje, codigo='peticion_invalida', status=400):
    return JsonResponse({'ok': False, 'error': codigo, 'mensaje': mensaje},
                        status=status)


MODO_OFICIAL = 'oficial'
MODO_LIBRE = 'libre'


def _modo_pedido(valor):
    """Normaliza el modo que llega del cliente.

    Cualquier cosa que no sea exactamente "libre" se trata como la partida
    normal. Es deliberado: ante un valor raro, lo seguro es tocar la partida
    de siempre y no inventarse una repetición.
    """
    return MODO_LIBRE if valor == MODO_LIBRE else MODO_OFICIAL


def _partida_de_modo(usuario, modo):
    """La fila de guardado que corresponde al modo. Devuelve None si no hay.

    En modo libre NO se crea nada: la repetición la abre el jugador desde la
    sección de capítulos, y hasta entonces no existe. Si el juego pidiera
    guardar en modo libre sin haberla abierto, lo correcto es no escribir
    nada en vez de inventar una repetición de un capítulo desconocido.
    """
    if modo == MODO_LIBRE:
        return PartidaLibre.objects.filter(usuario=usuario).first()
    return PartidaUsuario.objects.get_or_create(usuario=usuario)[0]


def _estado(partida):
    """Metadatos que el cliente usa para pintar el indicador de guardado."""
    return {
        'ok': True,
        'usuario_id': partida.usuario_id,
        'tiene_progreso': partida.tiene_progreso,
        'version': partida.version,
        'num_archivos': partida.num_archivos,
        'tamano_bytes': partida.tamano_bytes,
        'ultima_actualizacion': partida.ultima_actualizacion.isoformat(),
    }


# --------------------------------------------------------------------------- #
# Páginas
# --------------------------------------------------------------------------- #

@login_required
def portada(request):
    """Pantalla principal: hace las veces de menú principal del juego.

    Reúne el banner de capítulos y el mosaico de accesos, al estilo de la
    pantalla de inicio de Eldarya.
    """
    capitulos = estado_de_capitulos(request.user)

    # El cartel de cada capítulo en el banner: img/carteles/cartelN.jpg. El
    # capítulo que aún no tenga el suyo sale con el fondo liso de siempre.
    for fila in capitulos:
        fila['cartel'] = _cartel_del_capitulo(fila['numero'])

    return render(request, 'juego_app/portada.html', {
        'capitulos': capitulos,
        # El banner arranca en el capítulo que le toca al jugador, no en el
        # primero: así no tiene que buscarlo con las flechas.
        'capitulo_inicial': indice_del_capitulo_actual(capitulos),
    })


def _cartel_del_capitulo(numero):
    """Dirección de la imagen del capítulo para el banner, o '' si no hay.

    Para ponerle cartel a un capítulo nuevo basta con dejar la imagen en
    static/juego_app/img/carteles/ con el nombre cartelN.jpg.
    """
    ruta = 'juego_app/img/carteles/cartel%d.jpg' % numero
    return static(ruta) if finders.find(ruta) else ''


def _imagen_de_tarjeta(numero):
    """Imagen de fondo de la tarjeta del capítulo en /capitulos/, o ''.

    Para ponérsela a un capítulo nuevo basta con dejarla en
    static/juego_app/img/capitulos/ con el nombre capituloN.jpg. Sin imagen,
    la tarjeta se queda con su gris de siempre.
    """
    ruta = 'juego_app/img/capitulos/capitulo%d.jpg' % numero
    return static(ruta) if finders.find(ruta) else ''


def _compensar_si_rejuega_capitulo_cambiado(usuario, capitulo):
    """Abona los PA si va a rehacer un capítulo terminado que hemos cambiado.

    Es el tercero de los tres casos, y el que más fácil se confunde con los
    otros dos:

      - El capítulo que tenía A MEDIAS y hemos cambiado: se le ha roto la
        partida sin pedirle permiso, así que se le compensa en cuanto entra.
        Ese camino va por bonificacion_rehacer.
      - Un capítulo YA TERMINADO que hemos cambiado: no ha perdido nada. Sólo
        se le avisa, y puede ignorarlo para siempre.
      - Ese mismo capítulo, cuando decide rejugarlo: AHORA sí le cuesta
        tiempo, así que ahora se le compensa. Es esta función.

    Devuelve True si se ha concedido algo, para poder comprobarlo.
    """
    if capitulo is None:
        return False

    completado = (CapituloCompletado.objects
                  .filter(usuario=usuario, capitulo=capitulo)
                  .first())

    # No lo había terminado: no está rejugando nada, está jugándolo.
    if completado is None or not completado.firma:
        return False

    actual = FirmaCapitulo.objects.filter(capitulo=capitulo).first()
    if actual is None or actual.firma == completado.firma:
        return False

    _, creada = BonificacionRehacer.objects.get_or_create(
        usuario=usuario, capitulo=capitulo, firma=actual.firma,
        defaults={'puntos': PA_BONIFICACION_REHACER},
    )

    if not creada:
        return False

    bonificar_pa(usuario, PA_BONIFICACION_REHACER)

    # El aviso ya ha cumplido: ha entrado a rejugarlo.
    AvisoCapituloCambiado.objects.filter(
        usuario=usuario, capitulo=capitulo).update(vista=True)

    return True


@ensure_csrf_cookie
@never_cache
def inicio_juego(request):
    if not request.user.is_authenticated:
        return redirect('login')

    partida, _ = PartidaUsuario.objects.get_or_create(usuario=request.user)

    # El capítulo llega por la query string, así que puede ser cualquier cosa.
    # Se valida contra lo que esta cuenta puede jugar de verdad antes de
    # pasárselo al juego.
    capitulo = capitulo_jugable(request.user, request.GET.get('capitulo'))

    # ¿Repetición libre? Es un camino aparte y muy distinto: se relee un
    # capítulo ya terminado sin que nada de lo que pase cuente. Por eso sale
    # de aquí antes de tocar una sola línea del progreso.
    if _modo_pedido(request.GET.get('modo')) == MODO_LIBRE:
        return _abrir_repeticion_libre(request, capitulo)

    # Si había una repetición libre a medias, aquí NO se toca: el jugador
    # vuelve a su partida real y podrá retomarla luego desde la sección de
    # capítulos, que es de donde se entra a ella.

    # "?capitulo=N" es una ORDEN (empezar ese capítulo desde cero), y no puede
    # quedarse en la barra de direcciones: recargar la página, volver atrás
    # en el historial o tener otra pestaña abierta con esa dirección la
    # repetiría, y cada vez se rebobinaban el inventario y la biblioteca
    # aunque el juego siguiera en el capítulo de después. Por eso se cumple
    # una vez y se redirige a /jugar/ a secas; el número viaja en la sesión
    # sólo hasta la página siguiente (patrón Post/Redirect/Get).
    if 'capitulo' in request.GET:
        if capitulo is not None:
            _empezar_capitulo(request, partida, capitulo)
            request.session[CAPITULO_A_EMPEZAR] = capitulo
        return redirect('inicio_juego')

    capitulo = request.session.pop(CAPITULO_A_EMPEZAR, None)
    # Sólo vale si sigue siendo el capítulo a medias: si entre medias se ha
    # terminado o se ha pedido otro, ya no hay nada que empezar.
    if capitulo is not None and not (
            partida.capitulo_en_curso and partida.capitulo_actual is not None
            and partida.capitulo_actual.numero == capitulo):
        capitulo = None

    if capitulo is None:
        # Continuar: el juego carga su autoguardado, así que el capítulo que
        # vale es el de ese guardado. Si la web se ha quedado en otro, se
        # pone al día (ver _seguir_al_autoguardado).
        _seguir_al_autoguardado(partida)
        if debe_ir_a_capitulos(request.user):
            # Ya terminó el capítulo que tenía entre manos, así que no hay
            # nada que continuar: se le lleva a elegir el siguiente en vez de
            # dejarlo en la última línea de lo que ya jugó.
            return redirect('capitulos')

    # nombre_jugador no se pasa desde aquí: lo pone el context processor
    # perfil_jugador, que ya lo deja en todas las plantillas. La del juego lo
    # usa para dárselo a Ren'Py (ver window.PERFIL_JUGADOR en index.html).
    #
    # capitulo_en_juego es el que sale como título encima del juego
    # ("Capítulo 1: La llegada"). Se toma de la partida y no del número de
    # la URL porque al pulsar "Jugar" para continuar no llega ninguno: el
    # capítulo es el que el jugador tenía a medias.
    return render(request, 'juego_app/index.html', {
        'partida': partida,
        'capitulo': capitulo,
        'capitulo_en_juego': partida.capitulo_actual,
        'modo': MODO_OFICIAL,
    })


# Clave de sesión con el capítulo que se acaba de pedir empezar, entre la
# redirección y la página del juego.
CAPITULO_A_EMPEZAR = 'capitulo_a_empezar'


def _empezar_capitulo(request, partida, capitulo):
    """Deja la cuenta lista para jugar el capítulo `capitulo` desde cero."""
    # Desde este momento el jugador está en ese capítulo, aunque no lo haya
    # terminado. La sección tiene que reflejarlo ya: si vuelve a jugar el 1
    # teniendo hecho el 2, el 2 debe salir como "por delante" sin esperar a
    # que acabe la repetición.
    partida.capitulo_actual = Capitulo.objects.filter(numero=capitulo).first()
    partida.capitulo_en_curso = True
    partida.save(update_fields=['capitulo_actual', 'capitulo_en_curso'])

    # El juego empieza este capítulo desde cero, así que lo que se descubre
    # en él y en los siguientes vuelve a taparse en la biblioteca hasta que se
    # pase otra vez por cada escena. Y el inventario vuelve a como estaba al
    # empezarlo.
    olvidar_desde_capitulo(request.user, capitulo)
    rebobinar_inventario(request.user, capitulo)

    # Si está rejugando un capítulo que ya tenía terminado Y que hemos
    # cambiado desde entonces, es ahora cuando le cuesta tiempo rehacerlo, así
    # que es ahora cuando se le compensa. Hasta este momento sólo tenía un
    # aviso: su progreso estaba intacto y podía ignorarlo.
    _compensar_si_rejuega_capitulo_cambiado(request.user,
                                            partida.capitulo_actual)


def capitulo_del_autoguardado(partida):
    """Capítulo en el que está el autoguardado de la partida, o None.

    Es el que el juego va a cargar al continuar. Ren'Py apunta el capítulo en
    los metadatos de cada guardado (el "_capitulo" de _anotar_capitulo, en
    TFG_Videojuego/game/guardado.rpy), dentro del fichero "json" del .save,
    que es un zip. Cualquier cosa que no cuadre devuelve None: esto es una
    comprobación de más, y si no se puede hacer, se sigue como siempre.
    """
    if not partida.archivo_save:
        return None
    try:
        with partida.archivo_save.open('rb') as fichero:
            instantanea = json.loads(fichero.read().decode('utf-8'))
        for archivo in instantanea.get('archivos', []):
            nombre = archivo.get('nombre', '')
            if (archivo.get('zona') == 'saves' and nombre.startswith('auto-1')
                    and nombre.endswith('.save')):
                datos = base64.b64decode(archivo['datos'])
                with zipfile.ZipFile(io.BytesIO(datos)) as guardado:
                    metadatos = json.loads(guardado.read('json'))
                numero = metadatos.get('_capitulo')
                if isinstance(numero, int) and not isinstance(numero, bool):
                    return numero
                return None
    except Exception:  # fichero roto, a medio escribir o de otro formato
        return None
    return None


def _seguir_al_autoguardado(partida):
    """Pone la web en el capítulo en el que de verdad está la partida.

    La web y el juego pueden desincronizarse: si la web apunta el capítulo 1
    a medias pero el autoguardado está en el 2, el juego carga el 2 y la web
    seguía titulándolo "Capítulo 1", bloqueando el 2 en la sección y
    apuntando las decisiones en el capítulo equivocado. Manda el guardado,
    que es lo que el jugador tiene delante.

    Sólo se mueve a un capítulo publicado y al que se pueda haber llegado
    (todos los anteriores terminados): el guardado lo sube el navegador, y no
    debe servir para saltarse capítulos.
    """
    if not partida.capitulo_en_curso:
        return
    numero = capitulo_del_autoguardado(partida)
    actual = partida.capitulo_actual
    if numero is None or (actual is not None and actual.numero == numero):
        return
    destino = Capitulo.objects.filter(numero=numero, publicado=True).first()
    if destino is None:
        return
    anteriores = set(Capitulo.objects.filter(numero__lt=numero)
                     .values_list('pk', flat=True))
    terminados = set(CapituloCompletado.objects
                     .filter(usuario=partida.usuario, capitulo__in=anteriores)
                     .values_list('capitulo_id', flat=True))
    if anteriores != terminados:
        return
    partida.capitulo_actual = destino
    partida.save(update_fields=['capitulo_actual'])


def _abrir_repeticion_libre(request, capitulo):
    """Prepara una relectura que no toca la partida del jugador.

    Sólo se puede releer un capítulo TERMINADO. Si el número que llega no
    cumple, se manda al jugador a la sección de capítulos en vez de abrir el
    juego: es lo mismo que hace la validación de siempre, pero aquí además
    evita crear una repetición de algo que no se ha jugado.

    Si ya había una repetición de OTRO capítulo, se sustituye y su guardado se
    va a la basura. Sólo hay una relectura a la vez: son un borrador, y tener
    varios abiertos convertiría en un rompecabezas algo que existe para ser
    cómodo.
    """
    completados = set(
        CapituloCompletado.objects
        .filter(usuario=request.user)
        .values_list('capitulo__numero', flat=True)
    )

    if capitulo is None or capitulo not in completados:
        return redirect('capitulos')

    objetivo = Capitulo.objects.filter(numero=capitulo, publicado=True).first()
    if objetivo is None:
        return redirect('capitulos')

    repeticion = PartidaLibre.objects.filter(usuario=request.user).first()

    if repeticion is None:
        repeticion = PartidaLibre.objects.create(
            usuario=request.user, capitulo=objetivo)
    elif repeticion.capitulo_id != objetivo.pk:
        # Cambia de capítulo: lo que hubiera guardado de la relectura
        # anterior ya no sirve para nada.
        repeticion.borrar_progreso()
        repeticion.capitulo = objetivo
        repeticion.save(update_fields=['capitulo'])

    return render(request, 'juego_app/index.html', {
        'partida': repeticion,
        'capitulo': capitulo,
        'modo': MODO_LIBRE,
    })


def registro_usuario(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()  # Guardamos al usuario en la base de datos
            return redirect('login')  # Redirige a la pestaña de login
    else:
        form = UserCreationForm()

    # Los requisitos de la contraseña, uno por regla de
    # AUTH_PASSWORD_VALIDATORS y en el mismo orden. La plantilla los pinta
    # como una lista que se va marcando en verde o en rojo mientras se
    # escribe (ver comprobar_contrasena).
    requisitos = [validador.get_help_text()
                  for validador in get_default_password_validators()]

    return render(request, 'juego_app/registro.html', {
        'form': form,
        'requisitos': requisitos,
    })


# Más que de sobra para cualquier contraseña real. Sólo evita que alguien
# mande un texto enorme para tener al servidor comparándolo.
MAX_CONTRASENA = 256


@require_POST
@never_cache
def comprobar_contrasena(request):
    """Qué requisitos cumple una contraseña, mientras se escribe en el registro.

    Recibe {"usuario": ..., "contrasena": ...} y devuelve {"cumple": [...]},
    un sí o un no por cada regla de AUTH_PASSWORD_VALIDATORS, en el mismo
    orden en que registro.html pinta la lista.

    Se comprueba aquí, y no en el navegador, porque dos de las reglas no se
    pueden hacer allí: la de contraseñas comunes usa una lista de 20.000 que
    tiene Django, y la de parecerse al nombre de usuario usa su propio cálculo
    de similitud. Así, lo que sale en verde es exactamente lo que el
    formulario aceptará al enviarlo.

    No necesita sesión (es para crear la cuenta), no guarda nada y no deja
    rastro de la contraseña. La protección CSRF de siempre impide que la use
    otra web.
    """
    try:
        cuerpo = json.loads(request.body.decode('utf-8'))
    except (ValueError, UnicodeDecodeError):
        return _error('Cuerpo de la petición no válido.')

    if not isinstance(cuerpo, dict):
        return _error('El cuerpo debe ser un objeto JSON.')

    usuario = cuerpo.get('usuario') or ''
    contrasena = cuerpo.get('contrasena') or ''
    if not isinstance(usuario, str) or not isinstance(contrasena, str):
        return _error('El usuario y la contraseña deben ser texto.')
    if len(contrasena) > MAX_CONTRASENA:
        return _error(gettext('La contraseña es demasiado larga.'))

    # Un usuario sin guardar, sólo para que la regla de similitud tenga con
    # qué comparar. No toca la base de datos.
    candidato = User(username=usuario[:150])

    cumple = []
    for validador in get_default_password_validators():
        try:
            validador.validate(contrasena, candidato)
        except ValidationError:
            cumple.append(False)
        else:
            cumple.append(True)

    return JsonResponse({'cumple': cumple})


# --------------------------------------------------------------------------- #
# API de sincronización de partida
# --------------------------------------------------------------------------- #

@login_requerido_api
@require_GET
@never_cache
def estado_partida(request):
    partida, _ = PartidaUsuario.objects.get_or_create(usuario=request.user)
    return JsonResponse(_estado(partida))


@login_requerido_api
@require_GET
@never_cache
def cargar_partida(request):
    """Devuelve la instantánea guardada del usuario (o una vacía).

    Con ?modo=libre devuelve la de la repetición libre en vez de la partida
    real. Es la misma respuesta en los dos casos, así que el juego no tiene
    que saber en cuál está: se limita a restaurar lo que le llegue.
    """
    modo = _modo_pedido(request.GET.get('modo'))
    partida = _partida_de_modo(request.user, modo)

    if partida is None:
        # Modo libre sin repetición abierta. Se responde como una partida
        # vacía y no con un error: el juego tiene que poder arrancar igual.
        return JsonResponse({'ok': True, 'usuario_id': request.user.pk,
                             'modo': modo, 'tiene_progreso': False,
                             'version': 0, 'num_archivos': 0,
                             'tamano_bytes': 0, 'ultima_actualizacion': None,
                             'formato': FORMATO_SNAPSHOT, 'archivos': []})

    vacia = {**_estado(partida), 'modo': modo,
             'formato': FORMATO_SNAPSHOT, 'archivos': []}
    if not partida.tiene_progreso:
        return JsonResponse(vacia)

    # Si la instantánea guardada no se puede leer se responde con un error, no
    # con una partida vacía: el cliente entiende "vacía pero con versión" como
    # un reinicio y borraría los guardados que el jugador tenga en el
    # navegador. Con un error se queda como está y los vuelve a subir, que es
    # lo que arregla el fichero estropeado.
    try:
        with partida.archivo_save.open('rb') as fichero:
            contenido = json.loads(fichero.read().decode('utf-8'))
        archivos = contenido['archivos']
        if not isinstance(archivos, list):
            raise ValueError('El campo "archivos" no es una lista.')
    except (OSError, ValueError, KeyError, TypeError, UnicodeDecodeError):
        return _error(gettext('No se ha podido leer tu partida guardada.'),
                      codigo='instantanea_ilegible', status=503)

    return JsonResponse({**_estado(partida),
                         'modo': modo,
                         'formato': FORMATO_SNAPSHOT,
                         'archivos': archivos})


def _leer_snapshot_de_peticion(request):
    """Acepta tanto application/json como el FormData de sendBeacon.

    sendBeacon no permite cabeceras, así que en la ruta de descarga de página
    el cliente manda multipart con csrfmiddlewaretoken + snapshot.
    """
    tipo = (request.content_type or '').split(';')[0].strip()

    if tipo == 'application/json':
        if len(request.body) > MAX_BYTES_PETICION:
            raise ValueError('La partida enviada es demasiado grande.')
        return json.loads(request.body.decode('utf-8'))

    crudo = request.POST.get('snapshot')
    if crudo is None:
        raise ValueError('Falta el campo "snapshot".')
    if len(crudo) > MAX_BYTES_PETICION:
        raise ValueError('La partida enviada es demasiado grande.')
    return json.loads(crudo)


def _validar_archivos(archivos):
    """Devuelve [(zona, nombre, bytes)] o lanza ValueError con el motivo."""
    if not isinstance(archivos, list):
        raise ValueError('"archivos" debe ser una lista.')
    if len(archivos) > MAX_ARCHIVOS:
        raise ValueError(f'Demasiados ficheros de guardado (máx. {MAX_ARCHIVOS}).')

    validados = []
    total = 0
    vistos = set()

    for entrada in archivos:
        if not isinstance(entrada, dict):
            raise ValueError('Cada entrada de "archivos" debe ser un objeto.')

        # Las instantáneas antiguas no llevaban zona: eran todas de "saves".
        zona = entrada.get('zona') or 'saves'
        if zona not in ZONAS_VALIDAS:
            raise ValueError(f'Zona de guardado desconocida: {zona!r}')

        nombre = entrada.get('nombre')
        if not _nombre_permitido(zona, nombre):
            raise ValueError(f'Nombre de fichero no permitido: {zona}/{nombre!r}')
        if (zona, nombre) in vistos:
            raise ValueError(f'Fichero duplicado: {zona}/{nombre!r}')
        vistos.add((zona, nombre))

        try:
            datos = base64.b64decode(entrada.get('datos') or '', validate=True)
        except (binascii.Error, ValueError):
            raise ValueError(f'Los datos de {nombre!r} no son base64 válido.')

        if not datos:
            raise ValueError(f'El fichero {nombre!r} está vacío.')
        if len(datos) > MAX_BYTES_ARCHIVO:
            raise ValueError(f'El fichero {nombre!r} supera el tamaño máximo.')

        total += len(datos)
        if total > MAX_BYTES_TOTAL:
            raise ValueError('La partida supera el tamaño máximo por cuenta.')

        validados.append((zona, nombre, datos))

    if not validados:
        raise ValueError('No se ha enviado ningún fichero de guardado.')

    return validados, total


@login_requerido_api
@require_POST
@never_cache
def guardar_partida(request):
    """Guarda la instantánea del directorio de saves que manda el navegador."""
    try:
        cuerpo = _leer_snapshot_de_peticion(request)
    except RequestDataTooBig:
        # Django corta la lectura antes de que se pueda validar nada; sin este
        # caso el juego recibiría una página de error HTML en vez de JSON.
        return _error('La partida enviada es demasiado grande.',
                      codigo='demasiado_grande', status=413)
    except (UnreadablePostError, MultiPartParserError):
        # El navegador cortó la petición a mitad de enviarla. Ocurre al cerrar
        # la pestaña, o al cambiar de página justo mientras subía un
        # autoguardado; desde que terminar un capítulo lleva a la sección de
        # capítulos, pasa a menudo. No es un fallo del servidor: sin esto
        # Django respondía con un 500 y una página de error de 200 KB, que es
        # el error en rojo que salía en el terminal. El cliente ya no está
        # escuchando, así que basta con no romperse.
        return _error('La petición se ha cortado antes de llegar entera.',
                      codigo='peticion_incompleta', status=400)
    except (ValueError, UnicodeDecodeError) as exc:
        return _error(str(exc) or 'Cuerpo de la petición no válido.')

    if not isinstance(cuerpo, dict):
        return _error('El cuerpo debe ser un objeto JSON.')

    # La instantánea lleva grabada la cuenta que la produjo, y tiene que ser la
    # misma que la de la sesión.
    #
    # Sin esta comprobación bastaba con dejar el juego abierto en una pestaña y
    # entrar con otra cuenta en otra: la cookie de sesión es única para todo el
    # navegador, así que el sondeo de la pestaña vieja seguía subiendo su
    # partida y el servidor la escribía en la cuenta recién creada. El jugador
    # nuevo se encontraba la historia del anterior ya empezada.
    declarada = cuerpo.get('usuario_id')
    if declarada is None or str(declarada) != str(request.user.pk):
        return _error(
            'Esta partida es de otra cuenta. Recarga la página para seguir '
            'jugando con la cuenta actual.',
            codigo='cuenta_distinta', status=409,
        )

    # En qué partida se escribe. Por defecto, la de siempre.
    modo = _modo_pedido(cuerpo.get('modo'))
    if modo == MODO_LIBRE and not PartidaLibre.objects.filter(
            usuario=request.user).exists():
        # El juego dice estar en una repetición libre que aquí no consta.
        # Pasa si el jugador la descarta desde la web con el juego abierto.
        # Lo importante es NO caer en escribir esto en la partida real.
        return _error(gettext('No tienes ninguna repetición libre abierta.'),
                      codigo='sin_repeticion_libre', status=409)

    try:
        validados, total = _validar_archivos(cuerpo.get('archivos'))
    except ValueError as exc:
        return _error(str(exc), codigo='snapshot_invalido')

    # Se vuelve a serializar a partir de lo validado: así nunca se escribe en
    # disco nada que no haya pasado por los controles de arriba.
    normalizado = {
        'formato': FORMATO_SNAPSHOT,
        'archivos': [
            {'zona': zona,
             'nombre': nombre,
             'datos': base64.b64encode(datos).decode('ascii')}
            for zona, nombre, datos in validados
        ],
    }
    payload = json.dumps(normalizado, separators=(',', ':')).encode('utf-8')

    try:
        with transaction.atomic():
            if modo == MODO_LIBRE:
                partida = (PartidaLibre.objects
                           .select_for_update()
                           .get(usuario=request.user))
            else:
                partida = (PartidaUsuario.objects
                           .select_for_update()
                           .get_or_create(usuario=request.user)[0])
            # No se borra la instantánea anterior: AlmacenSobrescribible la
            # sustituye en el sitio. Borrar y volver a crear es lo que dejaba
            # ficheros huérfanos en Windows, y podía tumbar la petición con un
            # 500 si el borrado fallaba (ver el comentario del almacenamiento).
            partida.archivo_save.save(
                'partida.json', ContentFile(payload), save=False
            )
            partida.num_archivos = len(validados)
            partida.tamano_bytes = total
            partida.version += 1
            partida.save()
    except OperationalError:
        # SQLite sólo admite una escritura a la vez. La configuración de
        # DATABASES hace que las peticiones esperen su turno en vez de fallar,
        # pero si aun así se agota el plazo es mejor decirlo con un 503 que
        # caerse con un 500: el cliente reintenta solo unos milisegundos
        # después y no se pierde nada.
        return _error('La base de datos está ocupada. Se reintentará.',
                      codigo='base_ocupada', status=503)

    return JsonResponse({**_estado(partida), 'modo': modo})


@login_requerido_api
@require_POST
@never_cache
def reiniciar_partida(request):
    """Borra el progreso del usuario para empezar la historia de nuevo."""
    partida, _ = PartidaUsuario.objects.get_or_create(usuario=request.user)
    partida.borrar_progreso()
    return JsonResponse(_estado(partida))


# --------------------------------------------------------------------------- #
# Repetición libre
# --------------------------------------------------------------------------- #

def _cerrar_repeticion_libre(usuario):
    """Borra la repetición libre de esa cuenta, si la hubiera.

    Se usa tanto al terminarla como al descartarla: en los dos casos lo que
    queda es lo mismo, nada. La partida real ni se toca, que es justamente el
    motivo de que la repetición viva en otra fila y en otro fichero.
    """
    repeticion = PartidaLibre.objects.filter(usuario=usuario).first()
    if repeticion is None:
        return False

    if repeticion.archivo_save:
        repeticion.archivo_save.delete(save=False)
    repeticion.delete()
    return True


@login_requerido_api
@require_POST
@never_cache
def terminar_repeticion_libre(request):
    """El juego avisa de que la repetición libre ha llegado al final.

    Ojo con lo que NO hace: no marca el capítulo como completado ni mueve la
    posición del jugador. Una repetición libre no es canon, así que no debe
    dejar ninguna huella en el progreso; lo único que ocurre es que su
    guardado desaparece.
    """
    try:
        cuerpo = json.loads(request.body.decode('utf-8'))
    except (ValueError, UnicodeDecodeError):
        return _error('Cuerpo de la petición no válido.')

    if not isinstance(cuerpo, dict):
        return _error('El cuerpo debe ser un objeto JSON.')

    declarada = cuerpo.get('usuario_id')
    if declarada is None or str(declarada) != str(request.user.pk):
        return _error(gettext('Esta partida es de otra cuenta. Recarga la página.'),
                      codigo='cuenta_distinta', status=409)

    cerrada = _cerrar_repeticion_libre(request.user)
    return JsonResponse({'ok': True, 'habia_repeticion': cerrada})


@login_required
@require_POST
def descartar_repeticion_libre(request):
    """Botón "Descartar" de la sección de capítulos.

    Va por POST y no por GET porque borra algo: un enlace normal lo activaría
    cualquier cosa que precargue páginas.
    """
    _cerrar_repeticion_libre(request.user)
    messages.success(request, gettext('Se ha descartado la repetición libre.'))
    return redirect('capitulos')


# --------------------------------------------------------------------------- #
# Sección de capítulos
# --------------------------------------------------------------------------- #

@login_required
def lista_capitulos(request):
    """Página con una tarjeta por capítulo y el botón que le corresponde."""
    repeticion = (PartidaLibre.objects
                  .filter(usuario=request.user)
                  .select_related('capitulo')
                  .first())

    capitulos = estado_de_capitulos(request.user)
    for fila in capitulos:
        fila['imagen'] = _imagen_de_tarjeta(fila['numero'])

    # ¿Se puede retomar ahora la relectura que hubiera abierta?
    #
    # Puede que no: si el jugador ha empezado a repetir un capítulo anterior,
    # el de la relectura queda cerrado como cualquier otro por delante. En ese
    # caso el aviso de arriba explica por qué en vez de ofrecer un botón que
    # sólo devolvería a esta misma página.
    puede_retomarla = False
    if repeticion is not None:
        puede_retomarla = any(
            fila['numero'] == repeticion.capitulo.numero and fila['permite_libre']
            for fila in capitulos
        )

    return render(request, 'juego_app/capitulos.html', {
        'capitulos': capitulos,
        # Sólo puede haber una relectura abierta, así que con saber cuál es
        # basta para pintar el aviso de arriba y marcar su tarjeta.
        'repeticion_libre': repeticion,
        'capitulo_en_repeticion': repeticion.capitulo.numero if repeticion else None,
        'puede_retomar_relectura': puede_retomarla,
    })


@login_requerido_api
@require_POST
@never_cache
def completar_capitulo(request):
    """El juego avisa de que el jugador acaba de terminar un capítulo."""
    try:
        cuerpo = json.loads(request.body.decode('utf-8'))
    except (ValueError, UnicodeDecodeError):
        return _error('Cuerpo de la petición no válido.')

    if not isinstance(cuerpo, dict):
        return _error('El cuerpo debe ser un objeto JSON.')

    # Misma defensa que en guardar_partida: la petición lleva escrita la cuenta
    # que la produjo. Sin esto, una pestaña que se quedase abierta con la sesión
    # anterior le apuntaría capítulos a la cuenta que haya entrado después.
    declarada = cuerpo.get('usuario_id')
    if declarada is None or str(declarada) != str(request.user.pk):
        return _error(gettext('Esta partida es de otra cuenta. Recarga la página.'),
                      codigo='cuenta_distinta', status=409)

    try:
        capitulo = Capitulo.objects.get(numero=cuerpo.get('capitulo'),
                                        publicado=True)
    except (Capitulo.DoesNotExist, ValueError, TypeError):
        return _error('Ese capítulo no existe o no está publicado.',
                      codigo='capitulo_desconocido')

    # get_or_create: repetir un capítulo no duplica el registro ni falla.
    completado, creado = CapituloCompletado.objects.get_or_create(
        usuario=request.user, capitulo=capitulo
    )
    if not creado:
        # Se vuelve a guardar para que completado_en (auto_now) marque ahora.
        # Es lo que hace que, al repetir un capítulo viejo, sea ése y no otro
        # el que aparezca como "recién terminado" en la sección.
        completado.save()

    # Con qué versión del capítulo se ha jugado. Es lo que permite saber más
    # adelante si ha cambiado desde entonces. Se lee de la firma que el juego
    # informó al arrancar, no de la petición: así el jugador no puede decidir
    # que su capítulo "ya está al día" mandando lo que le convenga.
    firma_actual = FirmaCapitulo.objects.filter(capitulo=capitulo).first()
    if firma_actual is not None and completado.firma != firma_actual.firma:
        completado.firma = firma_actual.firma
        completado.save(update_fields=['firma'])
        # Ya ha visto la versión nueva: el aviso sobra.
        AvisoCapituloCambiado.objects.filter(
            usuario=request.user, capitulo=capitulo).update(vista=True)

    # El jugador se queda posicionado en el capítulo que acaba de terminar.
    # Con update_fields para no tocar ultima_actualizacion, que habla del
    # autoguardado y no de los capítulos.
    partida, _ = PartidaUsuario.objects.get_or_create(usuario=request.user)
    partida.capitulo_actual = capitulo
    partida.capitulo_en_curso = False
    partida.save(update_fields=['capitulo_actual', 'capitulo_en_curso'])

    return JsonResponse({'ok': True, 'capitulo': capitulo.numero})


# --------------------------------------------------------------------------- #
# Idioma
# --------------------------------------------------------------------------- #

@require_POST
def cambiar_idioma(request):
    """Guarda el idioma elegido con las banderas y vuelve a la página.

    Va sin login_required: el selector está también en el inicio de sesión y
    en el registro. Lo elegido se guarda en una cookie (ver idiomas.py).
    """
    from django.utils.http import url_has_allowed_host_and_scheme

    from .idiomas import codigos_disponibles

    idioma = request.POST.get('idioma')
    siguiente = request.POST.get('siguiente') or '/'
    # Sólo se vuelve a direcciones de esta misma web.
    if not url_has_allowed_host_and_scheme(siguiente, allowed_hosts={request.get_host()},
                                           require_https=request.is_secure()):
        siguiente = '/'
    respuesta = redirect(siguiente)
    if idioma in codigos_disponibles():
        respuesta.set_cookie(
            settings.LANGUAGE_COOKIE_NAME, idioma,
            max_age=settings.LANGUAGE_COOKIE_AGE, samesite='Lax',
        )
    return respuesta


# --------------------------------------------------------------------------- #
# Perfil del jugador
# --------------------------------------------------------------------------- #

@login_required
def perfil(request):
    """Ficha del jugador: nombre visible, cumpleaños, redes y biografía.

    El perfil se crea la primera vez que alguien entra aquí, no al registrarse.
    Así las cuentas que ya existían antes de que hubiera perfiles no necesitan
    ninguna migración de datos: la primera visita se lo monta.
    """
    ficha, _ = PerfilUsuario.objects.get_or_create(usuario=request.user)

    if request.method == 'POST':
        # request.FILES es lo que trae la foto: sin él, el formulario recibiría
        # el resto de campos y daría por hecho que no se ha subido ninguna.
        form = PerfilForm(request.POST, request.FILES, instance=ficha)
        redes = RedesFormSet(request.POST, instance=ficha)

        # Los dos is_valid() se evalúan siempre, sin cortocircuito: si sólo se
        # mirase el primero, un fallo en el nombre escondería los errores de
        # las redes y habría que guardar dos veces para verlos todos.
        form_ok = form.is_valid()
        redes_ok = redes.is_valid()

        if form_ok and redes_ok:
            form.save()
            redes.save()
            messages.success(request, gettext('Tu perfil se ha guardado.'))
            # Redirección después de guardar (patrón POST/Redirect/GET): así
            # recargar la página no vuelve a enviar el formulario, y la fila
            # en blanco para añadir otra red aparece limpia.
            return redirect('perfil')

        messages.error(request, gettext('Revisa los campos marcados en rojo.'))
    else:
        form = PerfilForm(instance=ficha)
        redes = RedesFormSet(instance=ficha)

    return _pagina_perfil(request, ficha, form, redes)


def _pagina_perfil(request, ficha=None, form=None, redes=None, **extra):
    """Pinta el Perfil. Lo usan también cambiar_contrasena y eliminar_cuenta
    para volver a enseñarlo con su ventana abierta y los errores dentro."""
    if ficha is None:
        ficha, _ = PerfilUsuario.objects.get_or_create(usuario=request.user)
    return render(request, 'juego_app/perfil.html', {
        'ficha': ficha,
        'form': form or PerfilForm(instance=ficha),
        'redes': redes or RedesFormSet(instance=ficha),
        'contrasena_form': extra.get('contrasena_form') or CambiarContrasenaForm(request.user),
        'eliminar_form': extra.get('eliminar_form') or EliminarCuentaForm(request.user),
        # La ventana que hay que abrir al cargar (si un envío tuvo errores).
        'dialogo_abierto': extra.get('dialogo_abierto', ''),
        # La tabla del zodiaco viaja a la página para que el signo se
        # actualice al elegir fecha, sin esperar a guardar.
        'tabla_signos': SIGNOS,
        'max_redes': MAX_REDES,
        'canciones': ficha.canciones.all(),
        'cancion_form': CancionForm(),
        'max_canciones': CancionLista.MAXIMO_POR_LISTA,
    })


# --------------------------------------------------------------------------- #
# Cuenta: cambiar la contraseña y eliminar la cuenta (al pie del Perfil)
# --------------------------------------------------------------------------- #

@login_required
@require_POST
def cambiar_contrasena(request):
    """Cambia la contraseña sin cerrar la sesión.

    update_session_auth_hash hace falta porque Django guarda en la sesión una
    huella de la contraseña: al cambiarla, sin esto, la sesión dejaría de
    valer y echaría al jugador al login.
    """
    form = CambiarContrasenaForm(request.user, request.POST)
    if form.is_valid():
        form.save()
        update_session_auth_hash(request, form.user)
        messages.success(request, gettext('Tu contraseña se ha cambiado.'))
        return redirect('perfil')
    return _pagina_perfil(request, contrasena_form=form, dialogo_abierto='contrasena')


@login_required
@require_POST
def eliminar_cuenta(request):
    """Borra la cuenta y todo lo suyo, previa contraseña.

    Lo de la base de datos se va solo con la cuenta (todo cuelga de ella con
    on_delete=CASCADE: perfil, redes, canciones, partida, PA, inventario,
    biblioteca, Love-o-metro...). Los ficheros no: la foto de perfil y las
    partidas guardadas se borran aquí a mano, que la protección de datos pide
    que no quede nada.
    """
    form = EliminarCuentaForm(request.user, request.POST)
    if not form.is_valid():
        return _pagina_perfil(request, eliminar_form=form, dialogo_abierto='eliminar')

    usuario = request.user
    ficheros = []
    ficha = PerfilUsuario.objects.filter(usuario=usuario).first()
    if ficha and ficha.foto:
        ficheros.append(ficha.foto)
    for modelo in (PartidaUsuario, PartidaLibre):
        partida = modelo.objects.filter(usuario=usuario).first()
        if partida and partida.archivo_save:
            ficheros.append(partida.archivo_save)

    with transaction.atomic():
        usuario.delete()
    for fichero in ficheros:
        try:
            fichero.delete(save=False)
        except OSError:
            pass

    logout(request)
    messages.success(request, gettext('Tu cuenta se ha eliminado. ¡Hasta pronto!'))
    return redirect('login')


# --------------------------------------------------------------------------- #
# Lista de música del perfil
# --------------------------------------------------------------------------- #

@login_required
@require_POST
def anadir_cancion(request):
    """Añade una canción (YouTube, SoundCloud o audio) al final de la lista."""
    ficha, _ = PerfilUsuario.objects.get_or_create(usuario=request.user)
    form = CancionForm(request.POST)

    if ficha.canciones.count() >= CancionLista.MAXIMO_POR_LISTA:
        messages.error(request, gettext('La lista ya tiene %d canciones, que es el '
                                        'máximo. Quita alguna para añadir otra.')
                       % CancionLista.MAXIMO_POR_LISTA)
    elif form.is_valid():
        ultima = ficha.canciones.order_by('-orden').first()
        origen, video_id, url = form.cleaned_data['enlace']
        CancionLista.objects.create(
            perfil=ficha,
            origen=origen,
            video_id=video_id,
            url=url,
            titulo=form.cleaned_data['titulo'],
            orden=(ultima.orden + 1) if ultima else 0,
        )
        messages.success(request, gettext('Canción añadida a tu lista.'))
    else:
        for errores in form.errors.values():
            for error in errores:
                messages.error(request, error)

    return redirect('perfil')


@login_required
@require_POST
def editar_cancion(request, pk):
    """Cambia el título o el enlace de una canción de la lista propia."""
    cancion = CancionLista.objects.filter(pk=pk, perfil__usuario=request.user).first()
    if cancion is None:
        raise Http404('Esa canción no está en tu lista.')

    form = CancionForm(request.POST)
    if form.is_valid():
        origen, video_id, url = form.cleaned_data['enlace']
        if (origen, video_id, url) != (cancion.origen, cancion.video_id, cancion.url):
            # Otro enlace: lo que se sabía del anterior ya no vale. Se vuelve
            # a probar si se puede oír.
            cancion.origen, cancion.video_id, cancion.url = origen, video_id, url
            cancion.reproducible = None
        cancion.titulo = form.cleaned_data['titulo']
        cancion.save()
        messages.success(request, gettext('Canción actualizada.'))
    else:
        for errores in form.errors.values():
            for error in errores:
                messages.error(request, error)
    return redirect('perfil')


@login_required
@require_POST
def quitar_cancion(request, pk):
    """Quita una canción de la lista. Sólo de la lista propia: si el número
    es de otra cuenta, es como si no existiera."""
    borradas, _ = CancionLista.objects.filter(
        pk=pk, perfil__usuario=request.user
    ).delete()
    if not borradas:
        raise Http404('Esa canción no está en tu lista.')
    messages.success(request, gettext('Canción quitada de tu lista.'))
    return redirect('perfil')


@login_requerido_api
@require_POST
@never_cache
def titular_cancion(request):
    """El navegador cuenta lo que ha averiguado de una canción al probarla.

    - "reproducible": si YouTube la deja sonar en esta web o no. Lo prueba el
      Perfil nada más añadirla, y el reproductor si falla más tarde.
    - "titulo": el del vídeo. Sólo rellena canciones que no tenían: si el
      jugador escribió uno, manda el suyo.
    """
    try:
        cuerpo = json.loads(request.body.decode('utf-8'))
        pk = int(cuerpo.get('cancion'))
        titulo = str(cuerpo.get('titulo') or '').strip()[:100]
        reproducible = cuerpo.get('reproducible')
    except (ValueError, TypeError, UnicodeDecodeError, AttributeError):
        return _error('Cuerpo de la petición no válido.')
    if not titulo and not isinstance(reproducible, bool):
        return _error('No hay nada que apuntar.')

    canciones = CancionLista.objects.filter(pk=pk, perfil__usuario=request.user)
    if not canciones.exists():
        return _error(gettext('Esa canción no está en tu lista.'), status=404)
    if isinstance(reproducible, bool):
        canciones.update(reproducible=reproducible)
    if titulo:
        canciones.filter(titulo='').update(titulo=titulo)
    return JsonResponse({'ok': True})


# --------------------------------------------------------------------------- #
# Biblioteca
# --------------------------------------------------------------------------- #

@login_required
def biblioteca(request):
    """Portada de la biblioteca: los tres apartados con su contador."""
    return render(request, 'juego_app/biblioteca.html', {
        'apartados': resumen_de_biblioteca(request.user),
    })


# Casillas de las cuadrículas de 5 x 5 (Archivos de la biblioteca e
# inventario).
CASILLAS_ARCHIVOS = 25


@login_required
def biblioteca_categoria(request, slug):
    """Lo que el jugador lleva descubierto en un apartado concreto."""
    # El slug viene de la dirección, así que se comprueba contra la lista de
    # apartados antes de usarlo. Uno inventado es un 404, no un error.
    categoria = categoria_por_slug(slug)
    if categoria is None:
        raise Http404('Ese apartado de la biblioteca no existe.')

    descubiertas, por_descubrir = entradas_de_categoria(
        request.user, categoria['clave']
    )

    # Archivos se pinta como una cuadrícula de 5 x 5: lo descubierto
    # primero, y el resto de casillas vacías, con un interrogante. Si algún
    # día hay más de 25, la cuadrícula simplemente sigue en otra fila.
    huecos = range(max(0, CASILLAS_ARCHIVOS - len(descubiertas)))

    return render(request, 'juego_app/biblioteca_categoria.html', {
        'apartado': categoria,
        'entradas': descubiertas,
        'por_descubrir': por_descubrir,
        'huecos': huecos,
    })


# --------------------------------------------------------------------------- #
# Inventario
# --------------------------------------------------------------------------- #

@login_required
@never_cache
def inventario(request):
    """Los objetos que lleva encima el jugador.

    never_cache a propósito: si el navegador sirviera esta página de su caché,
    recargar no arreglaría un inventario que se hubiera quedado a medias, que
    es justo para lo que está pensado recargar aquí.
    """
    rejilla, sin_usar, gastados = inventario_en_rejilla(request.user)

    return render(request, 'juego_app/inventario.html', {
        'objetos': rejilla,
        'total_sin_usar': sin_usar,
        'total_usados': gastados,
        'total': len(rejilla),
        # 25 casillas vacías para completar la cuadrícula de 5 x 5. Se pintan
        # todas y el JS enseña las que falten en cada pestaña, porque cada
        # una tiene un número distinto de objetos.
        'huecos': range(CASILLAS_ARCHIVOS),
    })


def _peticion_de_objeto(request):
    """Parte común de las dos rutas de la API: valida cuenta y clave."""
    try:
        cuerpo = json.loads(request.body.decode('utf-8'))
    except (ValueError, UnicodeDecodeError):
        return None, _error('Cuerpo de la petición no válido.')

    if not isinstance(cuerpo, dict):
        return None, _error('El cuerpo debe ser un objeto JSON.')

    # Misma defensa que en guardar_partida y completar_capitulo: la petición
    # lleva escrita la cuenta que la produjo. Sin esto, una pestaña que se
    # quedase abierta con la sesión anterior le daría objetos a la cuenta que
    # haya entrado después.
    declarada = cuerpo.get('usuario_id')
    if declarada is None or str(declarada) != str(request.user.pk):
        return None, _error(gettext('Esta partida es de otra cuenta. Recarga la página.'),
                            codigo='cuenta_distinta', status=409)

    clave = cuerpo.get('objeto')
    if not isinstance(clave, str) or not clave:
        return None, _error('Falta la clave del objeto.')

    return clave, None


@login_requerido_api
@require_POST
@never_cache
def coger_objeto(request):
    """El juego avisa de que el jugador acaba de coger un objeto.

    Es idempotente: pedirlo dos veces no da dos objetos. La respuesta dice con
    "entregado" si se ha añadido ahora o si la cuenta ya lo tenía, para que el
    juego pueda decidir si enseña el mensaje de "has conseguido...".
    """
    clave, fallo = _peticion_de_objeto(request)
    if fallo is not None:
        return fallo

    fila, entregado = entregar_objeto(request.user, clave)
    if fila is None:
        return _error('Ese objeto no existe o no está publicado.',
                      codigo='objeto_desconocido')

    return JsonResponse({'ok': True, 'objeto': clave, 'entregado': entregado,
                         'usado': fila.usado})


@login_requerido_api
@require_POST
@never_cache
def gastar_objeto(request):
    """El juego avisa de que el jugador acaba de usar un objeto."""
    clave, fallo = _peticion_de_objeto(request)
    if fallo is not None:
        return fallo

    fila, usado_ahora = usar_objeto(request.user, clave)
    if fila is None:
        return _error('El jugador no tiene ese objeto.',
                      codigo='objeto_no_tenido')

    return JsonResponse({'ok': True, 'objeto': clave, 'usado_ahora': usado_ahora,
                         'usado': fila.usado})


# --------------------------------------------------------------------------- #
# API de la biblioteca
# --------------------------------------------------------------------------- #

@login_requerido_api
@require_POST
@never_cache
def descubrir_en_biblioteca(request):
    """El juego avisa de que el jugador acaba de descubrir una ficha.

    Sólo se usa con las fichas que tienen clave, las que se desbloquean en una
    escena concreta (ver descubrir en script.rpy). Es idempotente: el juego
    vuelve a avisar cada vez que pasa por la escena, y eso no debe dar error.
    La respuesta dice con "nueva" si se ha apuntado ahora.

    En una repetición libre no se llama: lo corta sync_partida.js, igual que
    hace con el resto del progreso.
    """
    try:
        cuerpo = json.loads(request.body.decode('utf-8'))
    except (ValueError, UnicodeDecodeError):
        return _error('Cuerpo de la petición no válido.')

    if not isinstance(cuerpo, dict):
        return _error('El cuerpo debe ser un objeto JSON.')

    # Misma defensa que en el inventario: una pestaña abierta con la sesión
    # anterior no debe apuntarle descubrimientos a la cuenta de ahora.
    if not _cuenta_correcta(request, cuerpo):
        return _error(gettext('Esta partida es de otra cuenta. Recarga la página.'),
                      codigo='cuenta_distinta', status=409)

    clave = cuerpo.get('clave')
    if not isinstance(clave, str) or not clave:
        return _error('Falta la clave de la ficha.')

    entrada, nueva = descubrir_entrada(request.user, clave)
    if entrada is None:
        return _error('No hay ninguna ficha publicada con esa clave.',
                      codigo='ficha_desconocida', status=404)

    return JsonResponse({'ok': True, 'clave': clave, 'nueva': nueva})


# Lo que puede sumar o restar una sola decisión. El guion usa +5 y -5; el
# límite está para que una petición manipulada no ponga un millón.
APRECIO_MAXIMO_POR_DECISION = 50
_CLAVE_APRECIO = re.compile(r'^[a-z0-9_-]{1,60}$')


@login_requerido_api
@require_POST
@never_cache
def apuntar_aprecio(request):
    """El juego avisa de una decisión que cambia el Love-o-metro.

    Cuerpo: {"usuario_id", "personaje": "tio_glen", "decision": "glen_cuarto",
    "puntos": 5}. Es idempotente por decisión: volver a pasar por ella sólo
    cambia sus puntos, no los suma otra vez (ver DecisionAprecio). En una
    relectura libre no se llama: lo corta sync_partida.js.
    """
    try:
        cuerpo = json.loads(request.body.decode('utf-8'))
    except (ValueError, UnicodeDecodeError):
        return _error('Cuerpo de la petición no válido.')
    if not isinstance(cuerpo, dict):
        return _error('El cuerpo debe ser un objeto JSON.')

    if not _cuenta_correcta(request, cuerpo):
        return _error(gettext('Esta partida es de otra cuenta. Recarga la página.'),
                      codigo='cuenta_distinta', status=409)

    personaje = cuerpo.get('personaje')
    decision = cuerpo.get('decision')
    puntos = cuerpo.get('puntos')
    if not (isinstance(personaje, str) and _CLAVE_APRECIO.match(personaje)):
        return _error('Falta la clave del personaje.')
    if not (isinstance(decision, str) and _CLAVE_APRECIO.match(decision)):
        return _error('Falta la clave de la decisión.')
    if (not isinstance(puntos, int) or isinstance(puntos, bool)
            or abs(puntos) > APRECIO_MAXIMO_POR_DECISION):
        return _error('Los puntos tienen que ser un número entre -%d y %d.'
                      % (APRECIO_MAXIMO_POR_DECISION, APRECIO_MAXIMO_POR_DECISION))

    apuntar_decision_de_aprecio(request.user, personaje, decision, puntos)
    return JsonResponse({'ok': True, 'personaje': personaje,
                         'decision': decision, 'puntos': puntos})


# --------------------------------------------------------------------------- #
# API de PA (Puntos de Acción)
# --------------------------------------------------------------------------- #

def _cuenta_correcta(request, cuerpo):
    """Comprueba que la petición la manda la cuenta de la sesión.

    Misma defensa que en guardar_partida y en el inventario: una pestaña vieja
    con la sesión anterior no debe poder gastarle los PA a la cuenta que haya
    entrado después en el mismo navegador.
    """
    declarada = cuerpo.get('usuario_id')
    return declarada is not None and str(declarada) == str(request.user.pk)


@login_requerido_api
@require_GET
@never_cache
def estado_puntos(request):
    """Saldo actual. El juego lo pide al arrancar, antes del primer clic."""
    return JsonResponse(estado_pa(cartera_de(request.user)))


@login_requerido_api
@require_POST
@never_cache
def gastar_puntos(request):
    """Descuenta los PA de los pasos que ha dado el jugador.

    El juego los manda agrupados cada pocas décimas, no uno a uno: con un PA
    por clic, mandarlos de uno en uno serían cientos de peticiones por partida.

    La respuesta lleva el saldo de verdad, y el juego se queda con ése. Por eso
    da igual lo que diga el contador del navegador: quien lo manipule sólo
    consigue que su pantalla mienta hasta la siguiente respuesta.
    """
    # Igual que en guardar_partida: al cerrar la pestaña, lo que queda por
    # cobrar se manda con sendBeacon, que no admite cabeceras. En esa ruta
    # llega como formulario, con el testigo CSRF dentro del cuerpo.
    if (request.content_type or '').startswith('application/json'):
        try:
            cuerpo = json.loads(request.body.decode('utf-8'))
        except (ValueError, UnicodeDecodeError):
            return _error('Cuerpo de la petición no válido.')
    else:
        cuerpo = {'usuario_id': request.POST.get('usuario_id'),
                  'cantidad': request.POST.get('cantidad')}

    if not isinstance(cuerpo, dict):
        return _error('El cuerpo debe ser un objeto JSON.')
    if not _cuenta_correcta(request, cuerpo):
        return _error(gettext('Esta partida es de otra cuenta. Recarga la página.'),
                      codigo='cuenta_distinta', status=409)

    # Releer un capítulo terminado es gratis, así que un cobro marcado como
    # relectura se contesta sin descontar nada.
    #
    # Se comprueba además que esa relectura exista de verdad: si no, cualquiera
    # podría jugar gratis su partida normal con sólo añadir el modo a la
    # petición. Teniendo que haberla abierto antes, lo único que se puede
    # conseguir es no pagar por un capítulo que ya se pagó.
    if (_modo_pedido(cuerpo.get('modo')) == MODO_LIBRE
            and PartidaLibre.objects.filter(usuario=request.user).exists()):
        cartera = cartera_de(request.user)
        return JsonResponse({**estado_pa(cartera), 'gastados': 0,
                             'modo': MODO_LIBRE})

    cartera, gastados = gastar_pa(request.user, cuerpo.get('cantidad', 1))
    return JsonResponse({**estado_pa(cartera), 'gastados': gastados})


@login_requerido_api
@require_POST
@never_cache
def recoger_regalo(request):
    """Ingresa los PA del día al pulsar el regalo de junto al contador.

    Sólo una vez por día natural: si ya se recogió, contesta con el saldo de
    siempre y recogido=False, sin error, porque un doble clic no es un fallo.
    """
    cartera, recogido = recoger_regalo_diario(request.user)
    return JsonResponse({**estado_pa(cartera), 'recogido': recogido,
                         'ingresados': PA_DIARIOS if recogido else 0})


@login_requerido_api
@require_POST
@never_cache
def establecer_puntos(request):
    """Pone el saldo a mano. PROVISIONAL, sólo para pruebas.

    Se apaga con PA_EDITABLE=False en settings.py, y entonces esta ruta
    responde 403 aunque alguien la llame a pelo: no basta con quitar el botón
    de la cabecera.
    """
    if not getattr(settings, 'PA_EDITABLE', False):
        return _error('La edición manual de PA está desactivada.',
                      codigo='edicion_desactivada', status=403)

    try:
        cuerpo = json.loads(request.body.decode('utf-8'))
    except (ValueError, UnicodeDecodeError):
        return _error('Cuerpo de la petición no válido.')

    if not isinstance(cuerpo, dict):
        return _error('El cuerpo debe ser un objeto JSON.')

    try:
        saldo = int(cuerpo.get('saldo'))
    except (TypeError, ValueError):
        return _error('El saldo tiene que ser un número entero.')
    if saldo < 0:
        return _error('El saldo no puede ser negativo.')

    cartera = establecer_pa(request.user, saldo)
    return JsonResponse(estado_pa(cartera))


# --------------------------------------------------------------------------- #
# Tienda
# --------------------------------------------------------------------------- #

@login_required
@require_GET
def tienda(request):
    """Escaparate de paquetes de PA.

    Es una maqueta a propósito: no hay pasarela de pago, ni se apunta ninguna
    compra, ni existe forma de que un paquete sume PA a la cuenta.

    El require_GET no es decorativo: sin él la vista contestaría igual a un
    POST, y una tienda que responde a POST invita a pensar que en algún sitio
    se procesa algo. Aquí no se procesa nada, y el 405 lo deja dicho.

    Los botones se enseñan y el flujo se recorre hasta el resumen, que es lo
    que permite ver cómo quedaría la sección sin cobrar nada a nadie.
    """
    return render(request, 'juego_app/tienda.html', {
        'paquetes': catalogo(),
    })


# --------------------------------------------------------------------------- #
# Ayuda
# --------------------------------------------------------------------------- #

@login_required
@require_GET
def ayuda(request):
    """Preguntas frecuentes sobre cómo funciona la web.

    El contenido vive en juego_app/ayuda.py, junto al código que describe, y
    no en la base de datos: ver el comentario de ese fichero.
    """
    return render(request, 'juego_app/ayuda.html', {
        'secciones': sesiones_de_ayuda(),
        'total_preguntas': total_de_preguntas(),
    })


# --------------------------------------------------------------------------- #
# Créditos
# --------------------------------------------------------------------------- #

@login_required
@require_GET
def creditos(request):
    """Créditos del juego y de la web.

    De momento es una página provisional: el contenido se desarrollará más
    adelante.
    """
    return render(request, 'juego_app/creditos.html')


@login_requerido_api
@require_POST
@never_cache
def bonificacion_rehacer(request):
    """Abona los PA de compensación por tener que rehacer un capítulo.

    La pide el juego cuando descarta un guardado porque el capítulo por el que
    iba ha cambiado (ver elegir_autoguardado en TFG_Videojuego/game/script.rpy).

    Quién decide que corresponde es el servidor, no el juego. El juego sólo
    cuenta lo que le ha pasado; aquí se mira si esa compensación ya se pagó.
    Por eso da igual que alguien llame a esta ruta a mano o recargue la página
    diez veces: la terna (cuenta, capítulo, firma) sólo se paga una vez.

    Si más adelante se vuelve a tocar ese mismo capítulo, su firma cambia, la
    terna es nueva y entonces sí se vuelve a compensar, que es justo lo que
    tiene que pasar: se le ha vuelto a estropear la partida.
    """
    try:
        cuerpo = json.loads(request.body.decode('utf-8'))
    except (ValueError, UnicodeDecodeError):
        return _error('Cuerpo de la petición no válido.')

    if not isinstance(cuerpo, dict):
        return _error('El cuerpo debe ser un objeto JSON.')

    # Qué capítulo se ha perdido. El juego puede no saberlo: los guardados
    # anteriores a este sistema no lo llevaban apuntado. En ese caso se usa el
    # que la cuenta tenga en curso, que es lo que la web sí sabe.
    numero = cuerpo.get('capitulo')
    capitulo = None

    if numero is not None:
        try:
            capitulo = Capitulo.objects.filter(numero=int(numero)).first()
        except (TypeError, ValueError):
            return _error('El capítulo debe ser un número.')
    else:
        partida = PartidaUsuario.objects.filter(usuario=request.user).first()
        if partida is not None:
            capitulo = partida.capitulo_actual

    # La firma viaja como texto y entra en la clave de unicidad, así que se
    # recorta a lo que cabe en la columna y nunca es None: dos NULL no chocan
    # entre sí en un unique_together, y eso dejaría cobrar sin límite.
    firma = cuerpo.get('firma') or ''
    if not isinstance(firma, str):
        return _error('La firma debe ser texto.')
    firma = firma[:64]

    try:
        with transaction.atomic():
            bonificacion, creada = BonificacionRehacer.objects.get_or_create(
                usuario=request.user,
                capitulo=capitulo,
                firma=firma,
                defaults={'puntos': PA_BONIFICACION_REHACER},
            )
    except OperationalError:
        return _error('La base de datos está ocupada. Se reintentará.',
                      codigo='base_ocupada', status=503)

    if not creada:
        # Ya se pagó en su momento. No es un error: el juego pide la
        # compensación cada vez que arranca sin poder continuar, y eso puede
        # pasar varias veces seguidas mientras el jugador rehace el capítulo.
        cartera = cartera_de(request.user)
        return JsonResponse({**estado_pa(cartera),
                             'concedida': False, 'puntos': 0})

    cartera, ingresados = bonificar_pa(request.user, PA_BONIFICACION_REHACER)

    # Los datos del cartel viajan de vuelta para que el juego lo pueda sacar en
    # caliente, sin esperar a que el jugador cambie de página. El id es lo que
    # permite darlo por leído al cerrarlo.
    return JsonResponse({**estado_pa(cartera),
                         'concedida': True,
                         'puntos': ingresados,
                         'aviso_id': bonificacion.pk,
                         'capitulo': capitulo.numero if capitulo else None,
                         'titulo_capitulo': capitulo.traducido('titulo') if capitulo else ''})


@login_requerido_api
@require_POST
@never_cache
def cerrar_aviso_bonificacion(request):
    """Da por leído el cartel de la compensación.

    Lo llama el botón de cerrar. Se filtra por usuario además de por id para
    que nadie pueda marcar como leídos los avisos de otra cuenta mandando
    números a mano.
    """
    try:
        cuerpo = json.loads(request.body.decode('utf-8'))
    except (ValueError, UnicodeDecodeError):
        return _error('Cuerpo de la petición no válido.')

    if not isinstance(cuerpo, dict):
        return _error('El cuerpo debe ser un objeto JSON.')

    try:
        identificador = int(cuerpo.get('id'))
    except (TypeError, ValueError):
        return _error('Falta el identificador del aviso.')

    actualizadas = (BonificacionRehacer.objects
                    .filter(pk=identificador, usuario=request.user)
                    .update(avisada=True))

    return JsonResponse({'ok': True, 'cerrado': bool(actualizadas)})


@login_requerido_api
@require_POST
@never_cache
def registrar_firmas_capitulos(request):
    """El juego informa de la versión que tiene ahora mismo cada capítulo.

    Lo manda al arrancar (ver informar_de_las_firmas en
    TFG_Videojuego/game/guardado.rpy). Con esto el servidor puede contestar
    solo a la pregunta que importa: ¿ha cambiado algún capítulo desde que este
    jugador lo terminó?

    Hay tres situaciones y aquí se separan:

      - Un capítulo que el jugador NO ha terminado: no se hace nada. No puede
        echar de menos algo que no ha visto.
      - Un capítulo que terminó y que sigue igual: tampoco.
      - Un capítulo que terminó y que ha cambiado: se le deja un aviso. No se
        le regala nada todavía; su progreso está intacto y puede seguir hacia
        adelante. Los PA llegan sólo si decide rejugarlo.

    El capítulo que tenga a medias no se toca aquí: ése va por otro camino
    (elegir_autoguardado y bonificacion_rehacer), porque ahí sí se le ha
    estropeado la partida.
    """
    try:
        cuerpo = json.loads(request.body.decode('utf-8'))
    except (ValueError, UnicodeDecodeError):
        return _error('Cuerpo de la petición no válido.')

    if not isinstance(cuerpo, dict):
        return _error('El cuerpo debe ser un objeto JSON.')

    firmas = cuerpo.get('firmas')
    if not isinstance(firmas, dict):
        return _error('"firmas" debe ser un objeto {capitulo: firma}.')

    # Lo que esta cuenta tiene terminado, con la versión que llegó a ver.
    completados = {
        c.capitulo.numero: c
        for c in (CapituloCompletado.objects
                  .filter(usuario=request.user)
                  .select_related('capitulo'))
    }

    nuevos_avisos = []

    for clave, firma in firmas.items():
        try:
            numero = int(clave)
        except (TypeError, ValueError):
            continue
        if not isinstance(firma, str) or not firma:
            continue
        firma = firma[:64]

        capitulo = Capitulo.objects.filter(numero=numero).first()
        if capitulo is None:
            continue

        # La versión que corre ahora mismo, compartida por todas las cuentas.
        FirmaCapitulo.objects.update_or_create(
            capitulo=capitulo, defaults={'firma': firma})

        completado = completados.get(numero)
        if completado is None:
            # No lo ha jugado: no hay nada que avisarle.
            continue

        if not completado.firma:
            # Lo terminó antes de que existieran las firmas. Se adopta la
            # actual en silencio: avisar aquí sería avisar a todo el mundo de
            # un cambio que nadie ha hecho, la primera vez que esto corre.
            completado.firma = firma
            completado.save(update_fields=['firma'])
            continue

        if completado.firma == firma:
            continue

        # Lo jugó, y desde entonces ha cambiado.
        _, creado = AvisoCapituloCambiado.objects.get_or_create(
            usuario=request.user, capitulo=capitulo, firma=firma)
        if creado:
            nuevos_avisos.append(numero)

    return JsonResponse({'ok': True, 'avisos': nuevos_avisos})


@login_requerido_api
@require_POST
@never_cache
def cerrar_aviso_capitulo(request):
    """Da por leído el aviso de que un capítulo terminado ha cambiado."""
    try:
        cuerpo = json.loads(request.body.decode('utf-8'))
    except (ValueError, UnicodeDecodeError):
        return _error('Cuerpo de la petición no válido.')

    if not isinstance(cuerpo, dict):
        return _error('El cuerpo debe ser un objeto JSON.')

    try:
        identificador = int(cuerpo.get('id'))
    except (TypeError, ValueError):
        return _error('Falta el identificador del aviso.')

    actualizados = (AvisoCapituloCambiado.objects
                    .filter(pk=identificador, usuario=request.user)
                    .update(vista=True))

    return JsonResponse({'ok': True, 'cerrado': bool(actualizados)})
