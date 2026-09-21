"""Lógica de en qué estado está cada capítulo para un jugador concreto.

Vive en su propio fichero, y no dentro de las vistas, para poder probarla sin
navegador: recibe un usuario y devuelve datos, sin tocar peticiones ni
plantillas.
"""

from .models import Capitulo, CapituloCompletado, PartidaUsuario

PROXIMAMENTE = 'proximamente'
BLOQUEADO = 'bloqueado'
EMPEZAR = 'empezar'
REPETIR = 'repetir'
JUGADO = 'jugado'

TEXTO_BOTON = {
    PROXIMAMENTE: 'Próximamente',
    BLOQUEADO: 'Bloqueado',
    EMPEZAR: 'Empezar capítulo',
    REPETIR: 'Repetir capítulo',
    # Un capítulo que ya queda por detrás: mismo texto que el recién
    # terminado, porque volver a él es igual de repetirlo. Lo que lo
    # distingue es que la tarjeta se ve pálida.
    JUGADO: 'Repetir capítulo',
}


def estado_de_capitulos(usuario):
    """Devuelve la lista de capítulos con el estado que le toca a este usuario."""
    completados = dict(
        CapituloCompletado.objects
        .filter(usuario=usuario)
        .values_list('capitulo__numero', 'completado_en')
    )

    posicion = posicion_del_jugador(usuario, completados)

    filas = []
    # El primer capítulo nunca está bloqueado: no hay ninguno antes que terminar.
    anterior_terminado = True

    for capitulo in Capitulo.objects.all():
        ya_jugado = capitulo.numero in completados

        if not capitulo.publicado:
            estado = PROXIMAMENTE
        elif ya_jugado and capitulo.numero == posicion:
            # Donde está ahora mismo.
            estado = REPETIR
        elif ya_jugado and posicion is not None and capitulo.numero < posicion:
            # Ya jugado y por detrás: queda atrás, se pinta pálido.
            estado = JUGADO
        elif anterior_terminado or ya_jugado:
            # Por delante: da igual que lo jugara en su día, se ofrece como
            # el siguiente paso normal.
            estado = EMPEZAR
        else:
            estado = BLOQUEADO

        filas.append({
            'numero': capitulo.numero,
            'titulo': capitulo.titulo,
            'etiqueta_renpy': capitulo.etiqueta_renpy,
            'estado': estado,
            'texto_boton': TEXTO_BOTON[estado],
            'jugable': estado in (EMPEZAR, REPETIR, JUGADO),
            # Volver a un capítulo ya jugado sustituye la partida en curso, así
            # que hay que avisar. Empezar uno nuevo no pisa nada que el jugador
            # vaya a echar en falta.
            'avisa_sobrescritura': estado in (REPETIR, JUGADO),
            # Se pinta más apagado por estar ya visto, pero sigue pulsándose.
            'atenuado': estado == JUGADO,
        })
        anterior_terminado = capitulo.numero in completados

    return filas


def posicion_del_jugador(usuario, completados):
    """En qué capítulo está el jugador ahora mismo.

    Es el último que lanzó desde la sección, que es lo que apunta
    inicio_juego al abrir el juego con ?capitulo=N. Importa que sea el
    lanzado y no el terminado: si alguien vuelve a jugar el capítulo 1
    teniendo hecho también el 2, la lista debe mostrar el 2 como "lo que
    tienes por delante" desde el momento en que pulsa el botón, sin esperar a
    que acabe la repetición.

    Para quien nunca eligió capítulo (jugó del tirón desde el principio) se
    usa el último que terminó.
    """
    numero = (PartidaUsuario.objects
              .filter(usuario=usuario)
              .values_list('capitulo_actual__numero', flat=True)
              .first())
    if numero is not None:
        return numero

    if completados:
        return max(completados, key=completados.get)

    return None


def debe_ir_a_capitulos(usuario):
    """¿Pulsar "Jugar" tiene que llevar a elegir capítulo, y no al juego?

    Sí cuando no hay nada que continuar: el jugador terminó el capítulo que
    tenía entre manos y no ha empezado otro. Devolverlo al juego lo dejaría
    en la última línea de lo que ya jugó, que no sirve de nada.

    Si tiene un capítulo a medias se le deja seguir, AUNQUE ese capítulo ya lo
    hubiera completado en otra ocasión. Mirar sólo el registro de completados
    era el fallo: como no caduca, quien repetía un capítulo viejo no podía
    volver a su partida a medias, porque "Jugar" lo rebotaba a la lista.
    """
    partida = PartidaUsuario.objects.filter(usuario=usuario).first()

    if partida is None or partida.capitulo_en_curso:
        return False

    # Sin capítulo a medias: sólo se le manda a la lista si ya ha terminado
    # algo. A quien acaba de llegar se le deja entrar directo al juego.
    return CapituloCompletado.objects.filter(usuario=usuario).exists()


def capitulo_jugable(usuario, pedido):
    """Número de capítulo que este usuario puede jugar de verdad, o None.

    `pedido` llega de la query string, así que puede ser cualquier cosa: un
    capítulo bloqueado, uno sin publicar o basura. Nunca se devuelve nada que
    el jugador no tenga derecho a jugar, escriba lo que escriba en la barra de
    direcciones.
    """
    if not pedido:
        return None

    for fila in estado_de_capitulos(usuario):
        if str(fila['numero']) == str(pedido) and fila['jugable']:
            return fila['numero']

    return None
