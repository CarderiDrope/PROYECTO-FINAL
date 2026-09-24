"""Qué tiene descubierto cada jugador en la biblioteca.

Vive en su propio fichero, como capitulos.py, para poder probarlo sin
navegador: recibe un usuario y devuelve datos, sin tocar peticiones ni
plantillas.

La biblioteca no lleva un registro propio de descubrimientos. Lo que se ha
visto se deduce de por dónde va el jugador en la historia: cada entrada dice en
qué capítulo aparece, y se desbloquea cuando el jugador llega a ese capítulo.
Así no hace falta que el guion de Ren'Py avise de nada, y repetir un capítulo
viejo no puede "desdescubrir" lo que ya se vio, porque lo que cuenta es el
capítulo más lejano al que se ha llegado.
"""

from .capitulos import posicion_del_jugador
from .models import CapituloCompletado, EntradaBiblioteca, PartidaUsuario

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
        'nombre': 'Lugares',
        'singular': 'lugar',
        # El plural va escrito, no se forma con un sufijo: en español no se
        # construye igual en las tres palabras (lugar -> lugares, pero
        # personaje -> personajes), y el filtro pluralize de Django sólo sabe
        # añadir siempre la misma terminación.
        'plural': 'lugares',
        'icono': '🗺️',
        'pie': 'Los sitios por los que has pasado',
        'vacio': 'No se ha descubierto aún ningún lugar. Los sitios que '
                 'visites en la historia se irán guardando aquí.',
    },
    {
        'clave': PERSONAJE,
        'slug': 'personajes',
        'nombre': 'Personajes',
        'singular': 'personaje',
        'plural': 'personajes',
        'icono': '👤',
        'pie': 'La gente que te has ido encontrando',
        'vacio': 'No se ha descubierto aún ningún personaje. Quien vayas '
                 'conociendo aparecerá en esta ficha.',
    },
    {
        'clave': ARCHIVO,
        'slug': 'archivos',
        'nombre': 'Archivos',
        'singular': 'archivo',
        'plural': 'archivos',
        'icono': '📄',
        'pie': 'Notas, cartas y documentos que has encontrado',
        'vacio': 'No se ha descubierto aún ningún archivo. Los documentos que '
                 'encuentres se podrán releer desde aquí.',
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

    return alcanzados


def _entradas_publicadas(clave=None):
    consulta = EntradaBiblioteca.objects.filter(
        publicada=True, capitulo__publicado=True
    ).select_related('capitulo')
    if clave is not None:
        consulta = consulta.filter(categoria=clave)
    return consulta


def resumen_de_biblioteca(usuario):
    """Una fila por apartado, con cuántas entradas lleva descubiertas.

    Es lo que pinta la portada de la biblioteca: los tres botones grandes con
    su contador debajo.
    """
    alcanzados = capitulos_alcanzados(usuario)

    # Una sola consulta para los tres apartados: se cuenta en Python en vez de
    # lanzar un COUNT por categoría.
    totales = {categoria['clave']: 0 for categoria in CATEGORIAS}
    descubiertas = dict(totales)

    for entrada in _entradas_publicadas():
        totales[entrada.categoria] += 1
        if entrada.capitulo.numero in alcanzados:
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


def entradas_de_categoria(usuario, clave):
    """Lo que este jugador tiene descubierto en un apartado.

    Devuelve sólo lo descubierto, nunca lo que queda por ver: enseñar los
    títulos de lo que aún no ha aparecido sería destripar la historia. De lo
    que falta se dice únicamente cuántas entradas son, que es el aliciente de
    seguir jugando sin contar nada.
    """
    alcanzados = capitulos_alcanzados(usuario)

    descubiertas = []
    por_descubrir = 0

    for entrada in _entradas_publicadas(clave):
        if entrada.capitulo.numero in alcanzados:
            descubiertas.append({
                'nombre': entrada.nombre,
                'descripcion': entrada.descripcion,
                'capitulo_numero': entrada.capitulo.numero,
                'capitulo_titulo': entrada.capitulo.titulo,
            })
        else:
            por_descubrir += 1

    return descubiertas, por_descubrir
