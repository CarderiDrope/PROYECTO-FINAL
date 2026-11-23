"""Qué tiene descubierto cada jugador en la biblioteca.

Vive en su propio fichero, como capitulos.py, para poder probarlo sin
navegador: recibe un usuario y devuelve datos, sin tocar peticiones ni
plantillas.

Hay dos clases de fichas:

- Sin clave: lo que se ha visto se deduce de por dónde va el jugador en la
  historia. Cada entrada dice en qué capítulo aparece, y se desbloquea cuando
  el jugador llega a ese capítulo. No hace falta que el guion avise de nada.

- Con clave: se desbloquean en una escena concreta, no al empezar el
  capítulo. Esas sí las avisa el guion, con descubrir("clave") (script.rpy),
  y quedan apuntadas en EntradaDescubierta. Sólo cuenta lo apuntado.

Una ficha con clave puede tener además etapas (EtapaEntrada): actualizaciones
que se destapan más adelante, también con descubrir("clave"), y que cambian
su descripción y, si hace falta, su nombre. Es lo que permite que un personaje
se presente como "???" y su ficha se complete cuando se descubre quién es.

En las descripciones, **texto** sale en negrita (ver _descripcion_en_html).

Repetir un capítulo desde cero (la repetición OFICIAL) sí vuelve a tapar las
fichas con clave y las etapas de ese capítulo y de los siguientes: es empezar de nuevo
desde ahí, y se van destapando otra vez al pasar por cada escena (ver
olvidar_desde_capitulo). La relectura libre no toca nada. Las fichas sin
clave siguen la regla de siempre: lo más lejos que se ha llegado.
"""

import re

from django.contrib.staticfiles import finders
from django.template.defaultfilters import linebreaksbr
from django.templatetags.static import static
from django.utils.html import escape
from django.utils.translation import gettext_lazy
from django.utils.safestring import mark_safe

from .capitulos import posicion_del_jugador
from .models import (CapituloCompletado, DecisionAprecio, EntradaBiblioteca,
                     EntradaDescubierta, EtapaDescubierta, EtapaEntrada,
                     PartidaUsuario)

# **texto** -> <strong>texto</strong>. Sin saltos de línea dentro, para que
# un asterisco suelto no se coma medio párrafo.
_NEGRITA = re.compile(r'\*\*([^*\n]+?)\*\*')

LUGAR = 'lugar'
PERSONAJE = 'personaje'
ARCHIVO = 'archivo'

# El orden de esta lista es el orden en que salen los tres apartados.
#
# La clave "slug" es lo que viaja en la dirección (/biblioteca/lugares/) y va
# en plural, que es como se lee bien un listado; la clave de la categoría va en
# singular porque describe una entrada suelta.
CATEGORIAS = [
    {
        'clave': LUGAR,
        'slug': 'lugares',
        'nombre': gettext_lazy('Lugares'),
        'singular': gettext_lazy('lugar'),
        # El plural va escrito, no se forma con un sufijo: en español no se
        # construye igual en las tres palabras (lugar -> lugares, pero
        # personaje -> personajes), y el filtro pluralize de Django sólo sabe
        # añadir siempre la misma terminación.
        'plural': gettext_lazy('lugares'),
        'icono': '🗺️',
        'pie': gettext_lazy('Los sitios por los que has pasado'),
        'vacio': gettext_lazy('No se ha descubierto aún ningún lugar. Los sitios que '
                 'visites en la historia se irán guardando aquí.'),
    },
    {
        'clave': PERSONAJE,
        'slug': 'personajes',
        'nombre': gettext_lazy('Personajes'),
        'singular': gettext_lazy('personaje'),
        'plural': gettext_lazy('personajes'),
        'icono': '👤',
        'pie': gettext_lazy('La gente que te has ido encontrando'),
        'vacio': gettext_lazy('No se ha descubierto aún ningún personaje. Quien vayas '
                 'conociendo aparecerá en esta ficha.'),
    },
    {
        'clave': ARCHIVO,
        'slug': 'archivos',
        'nombre': gettext_lazy('Archivos'),
        'singular': gettext_lazy('archivo'),
        'plural': gettext_lazy('archivos'),
        'icono': '📄',
        'pie': gettext_lazy('Notas, cartas y documentos que has encontrado'),
        'vacio': gettext_lazy('No se ha descubierto aún ningún archivo. Los documentos que '
                 'encuentres se podrán releer desde aquí.'),
    },
]

CATEGORIAS_POR_SLUG = {categoria['slug']: categoria for categoria in CATEGORIAS}
CATEGORIAS_POR_CLAVE = {categoria['clave']: categoria for categoria in CATEGORIAS}


def categoria_por_slug(slug):
    """Devuelve los datos de una categoría, o None si el slug no existe.

    El slug llega de la dirección, así que puede ser cualquier cosa: la vista
    lo pasa por aquí antes de usarlo.
    """
    return CATEGORIAS_POR_SLUG.get(slug)


def capitulos_alcanzados(usuario):
    """Números de capítulo a los que este jugador ha llegado.

    "Llegar" es más amplio que "terminar": cuenta también el capítulo que se
    está jugando ahora mismo, porque lo que se ve dentro de él ya se ha visto
    aunque no se haya llegado al final.

    Son tres las formas de haber llegado a un capítulo:

    - Haberlo terminado, que queda apuntado en CapituloCompletado.
    - Tenerlo entre manos: es el que apunta PartidaUsuario.capitulo_actual al
      lanzarlo desde la sección de capítulos.
    - Haber empezado a jugar del tirón, sin pasar por la sección. En ese caso
      no hay capitulo_actual, pero si la cuenta tiene partida guardada es que
      el jugador está dentro del primer capítulo, así que ése cuenta.

    Para una cuenta recién hecha, que no ha jugado nada, devuelve un conjunto
    vacío: de ahí salen los tres apartados en blanco.
    """
    return _capitulos_del_jugador(usuario)[0]


def _capitulos_del_jugador(usuario):
    """(capítulos alcanzados, capítulos terminados), con una sola consulta."""
    completados = dict(
        CapituloCompletado.objects
        .filter(usuario=usuario)
        .values_list('capitulo__numero', 'completado_en')
    )

    alcanzados = set(completados)

    posicion = posicion_del_jugador(usuario, completados)
    if posicion is not None:
        alcanzados.add(posicion)

    if not alcanzados:
        partida = PartidaUsuario.objects.filter(usuario=usuario).first()
        if partida is not None and partida.tiene_progreso:
            alcanzados.add(1)

    return alcanzados, set(completados)


class _Progreso:
    """Lo que hace falta saber de un jugador para decidir qué tiene visto.

    Se calcula una vez por página y luego se pregunta ficha a ficha, para no
    lanzar consultas dentro del bucle.
    """

    def __init__(self, usuario):
        self.alcanzados, _ = _capitulos_del_jugador(usuario)
        self.descubiertas = set(
            EntradaDescubierta.objects
            .filter(usuario=usuario)
            .values_list('entrada_id', flat=True)
        )
        self.etapas = set(
            EtapaDescubierta.objects
            .filter(usuario=usuario)
            .values_list('etapa_id', flat=True)
        )

    def ha_visto(self, entrada):
        if not entrada.clave:
            return entrada.capitulo.numero in self.alcanzados
        # Sólo lo apuntado. Haber terminado el capítulo no basta: al
        # repetirlo desde cero se tapan sus fichas, y si contase lo
        # terminado reaparecerían todas de golpe sin volver a pasar por ellas.
        #
        # Una etapa destapada también enseña su ficha: si se llega a la
        # actualización, es que se conoce lo que actualiza.
        return (entrada.pk in self.descubiertas
                or any(e.pk in self.etapas for e in entrada.etapas.all()))

    def como_se_ve(self, entrada):
        """(nombre, descripción) tal como los tiene este jugador ahora.

        Parte de la ficha y le aplica, en orden, las etapas destapadas: cada
        una sustituye la descripción, y el nombre si trae uno. Las etapas
        llegan ya ordenadas por capítulo y orden (Meta de EtapaEntrada), así
        que la última aplicada es la más avanzada.
        """
        nombre, descripcion = entrada.traducido('nombre'), entrada.traducido('descripcion')
        for etapa in entrada.etapas.all():
            if etapa.pk in self.etapas:
                nombre = etapa.traducido('nombre') or nombre
                descripcion = etapa.traducido('descripcion')
        return nombre, descripcion


def _descripcion_en_html(texto):
    """La descripción lista para la plantilla: escapada, con negritas y saltos.

    Primero se escapa, para que nada de lo escrito en el admin pueda colar
    HTML, y después se añaden las únicas etiquetas permitidas: <strong> para
    **texto** y <br> para los saltos de línea.
    """
    html = _NEGRITA.sub(r'<strong>\1</strong>', escape(texto))
    return mark_safe(linebreaksbr(html, autoescape=False))


def descubrir_entrada(usuario, clave):
    """Apunta que este jugador acaba de descubrir la ficha con esa clave.

    La clave puede ser la de una ficha o la de una de sus etapas.

    Devuelve (lo descubierto, nueva). Lo descubierto es None si no hay
    ninguna ficha publicada ni etapa con esa clave. nueva dice si se ha
    apuntado ahora o si ya lo estaba: el juego llama a esto cada vez que pasa
    por la escena, también al repetir el capítulo, y no debe dar error ni
    duplicar nada.
    """
    entrada = _entradas_publicadas().filter(clave=clave).first()
    if entrada is not None:
        _, nueva = EntradaDescubierta.objects.get_or_create(
            usuario=usuario, entrada=entrada)
        return entrada, nueva

    etapa = (EtapaEntrada.objects
             .filter(clave=clave, entrada__publicada=True,
                     entrada__capitulo__publicado=True)
             .first())
    if etapa is not None:
        _, nueva = EtapaDescubierta.objects.get_or_create(
            usuario=usuario, etapa=etapa)
        return etapa, nueva

    return None, False


def olvidar_desde_capitulo(usuario, numero):
    """Vuelve a tapar las fichas con clave del capítulo `numero` en adelante.

    Se llama al repetir un capítulo desde cero (inicio_juego con
    ?capitulo=N): la historia vuelve a empezar desde ahí, así que lo que se
    descubre en ese capítulo y en los siguientes tiene que volver a
    descubrirse. Lo de los capítulos anteriores no se toca.

    Lo mismo con las etapas: cada una se tapa según SU capítulo, no el de
    su ficha. Así, repetir el capítulo 2 devuelve a un personaje a como se
    le conoció en el 1, sin taparlo del todo.

    Devuelve cuántas fichas y etapas se han tapado.
    """
    fichas, _ = (EntradaDescubierta.objects
                 .filter(usuario=usuario,
                         entrada__capitulo__numero__gte=numero)
                 .delete())
    etapas, _ = (EtapaDescubierta.objects
                 .filter(usuario=usuario,
                         etapa__capitulo__numero__gte=numero)
                 .delete())
    # Y lo decidido en esos capítulos deja de contar en el Love-o-metro:
    # se volverá a decidir al pasar otra vez por ahí.
    DecisionAprecio.objects.filter(
        usuario=usuario, capitulo__numero__gte=numero
    ).delete()
    return fichas + etapas


# --- Love-o-metro ------------------------------------------------------------

# Hasta dónde llega la barra a cada lado. Los puntos pueden pasarse (la cifra
# lo dice), pero la barra se queda llena.
LOVE_O_METRO_MAXIMO = 50


def apuntar_decision_de_aprecio(usuario, personaje, decision, puntos):
    """Apunta (o cambia) una decisión del Love-o-metro.

    El capítulo es en el que está el jugador ahora: es lo que permite
    olvidarla si lo repite desde cero.
    """
    partida = PartidaUsuario.objects.filter(usuario=usuario).first()
    capitulo = partida.capitulo_actual if partida else None
    fila, _ = DecisionAprecio.objects.update_or_create(
        usuario=usuario, decision=decision,
        defaults={'personaje': personaje, 'puntos': puntos, 'capitulo': capitulo},
    )
    return fila


def love_o_metro_de(usuario):
    """{clave del personaje: puntos} con lo que lleva este jugador."""
    from django.db.models import Sum

    return dict(DecisionAprecio.objects
                .filter(usuario=usuario)
                .values_list('personaje')
                .annotate(total=Sum('puntos'))
                .values_list('personaje', 'total'))


def _barra_love_o_metro(puntos):
    """Lo que necesita la plantilla para pintar la barra.

    Se enseña en porcentaje: LOVE_O_METRO_MAXIMO puntos es el 100 %. Por
    debajo de cero el porcentaje sale negativo (así se dice, sin rodeos, que
    le caes mal) y la barra se queda vacía; "ancho" es lo que se rellena.
    """
    porcentaje = int(puntos * 100 / LOVE_O_METRO_MAXIMO)
    return {
        'puntos': puntos,
        'porcentaje': porcentaje,
        'ancho': max(0, min(100, porcentaje)),
        'sentido': 'positivo' if puntos > 0 else 'negativo' if puntos < 0 else 'neutro',
    }


def _entradas_publicadas(clave=None):
    consulta = EntradaBiblioteca.objects.filter(
        publicada=True, capitulo__publicado=True
    ).select_related('capitulo').prefetch_related('etapas')
    if clave is not None:
        consulta = consulta.filter(categoria=clave)
    return consulta


def resumen_de_biblioteca(usuario):
    """Una fila por apartado, con cuántas entradas lleva descubiertas.

    Es lo que pinta la portada de la biblioteca: los tres botones grandes con
    su contador debajo.
    """
    progreso = _Progreso(usuario)

    # Una sola consulta para los tres apartados: se cuenta en Python en vez de
    # lanzar un COUNT por categoría.
    totales = {categoria['clave']: 0 for categoria in CATEGORIAS}
    descubiertas = dict(totales)

    for entrada in _entradas_publicadas():
        totales[entrada.categoria] += 1
        if progreso.ha_visto(entrada):
            descubiertas[entrada.categoria] += 1

    filas = []
    for categoria in CATEGORIAS:
        clave = categoria['clave']
        filas.append({
            **categoria,
            'total': totales[clave],
            'descubiertas': descubiertas[clave],
            'vacia': descubiertas[clave] == 0,
        })

    return filas


def _imagen_de_ficha(entrada):
    """Imagen de la ficha, o '' si no tiene.

    Va por la clave de la ficha: para ponérsela basta con dejar
    static/juego_app/img/biblioteca/fichas/<clave>.jpg. Las fichas sin clave,
    o sin imagen, se ven sólo con su texto.
    """
    if not entrada.clave:
        return ''
    ruta = 'juego_app/img/biblioteca/fichas/%s.jpg' % entrada.clave
    return static(ruta) if finders.find(ruta) else ''


def entradas_de_categoria(usuario, clave):
    """Lo que este jugador tiene descubierto en un apartado.

    Devuelve sólo lo descubierto, nunca lo que queda por ver: enseñar los
    títulos de lo que aún no ha aparecido sería destripar la historia. De lo
    que falta se dice únicamente cuántas entradas son, que es el aliciente de
    seguir jugando sin contar nada.
    """
    progreso = _Progreso(usuario)
    aprecio = love_o_metro_de(usuario) if clave == EntradaBiblioteca.PERSONAJE else {}

    descubiertas = []
    por_descubrir = 0

    for entrada in _entradas_publicadas(clave):
        if progreso.ha_visto(entrada):
            nombre, descripcion = progreso.como_se_ve(entrada)
            descubiertas.append({
                'nombre': nombre,
                'descripcion': descripcion,
                'descripcion_html': _descripcion_en_html(descripcion),
                'capitulo_numero': entrada.capitulo.numero,
                'capitulo_titulo': entrada.capitulo.traducido('titulo'),
                'imagen': _imagen_de_ficha(entrada),
                # Sólo los personajes tienen Love-o-metro.
                'love_o_metro': (_barra_love_o_metro(aprecio.get(entrada.clave, 0))
                                 if entrada.categoria == EntradaBiblioteca.PERSONAJE
                                 else None),
            })
        else:
            por_descubrir += 1

    return descubiertas, por_descubrir
