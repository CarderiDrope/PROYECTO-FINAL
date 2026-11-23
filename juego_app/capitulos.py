"""Lógica de en qué estado está cada capítulo para un jugador concreto.

Vive en su propio fichero, y no dentro de las vistas, para poder probarla sin
navegador: recibe un usuario y devuelve datos, sin tocar peticiones ni
plantillas.
"""

from django.utils.translation import gettext_lazy

from .models import Capitulo, CapituloCompletado, PartidaUsuario

PROXIMAMENTE = 'proximamente'
BLOQUEADO = 'bloqueado'
EMPEZAR = 'empezar'
REPETIR = 'repetir'
JUGADO = 'jugado'

TEXTO_BOTON = {
    PROXIMAMENTE: gettext_lazy('Próximamente'),
    BLOQUEADO: gettext_lazy('Bloqueado'),
    EMPEZAR: gettext_lazy('Empezar capítulo'),
    REPETIR: gettext_lazy('Repetir capítulo'),
    # Un capítulo que ya queda por detrás: mismo texto que el recién
    # terminado, porque volver a él es igual de repetirlo. Lo que lo
    # distingue es que la tarjeta se ve pálida.
    JUGADO: gettext_lazy('Repetir capítulo'),
}


# Lo que dice el banner de la portada sobre cada capítulo. Va aquí, al lado
# de TEXTO_BOTON, porque es lo mismo: una traducción del estado a algo que el
# jugador entienda. Tenerlos juntos evita que uno diga una cosa y otro otra.
# Un capítulo bloqueado lo puede estar por dos motivos muy distintos, y
# decirle al jugador el que no es resulta desconcertante: si está repitiendo el
# capítulo 1, "termina el capítulo anterior" no le dice nada, porque el
# anterior lo terminó hace tiempo.
TEXTO_BANNER_REPETICION = gettext_lazy('Estás repitiendo un capítulo anterior. '
                                       'Termínalo y este volverá a abrirse.')

TEXTO_BANNER = {
    PROXIMAMENTE: gettext_lazy('Todavía se está escribiendo. Vuelve otro día.'),
    BLOQUEADO: gettext_lazy('Termina el capítulo anterior para poder abrir éste.'),
    EMPEZAR: gettext_lazy('Es por donde te toca seguir.'),
    REPETIR: gettext_lazy('Aquí lo dejaste. Puedes volver a jugarlo cuando quieras.'),
    JUGADO: gettext_lazy('Ya lo terminaste. Repetirlo sustituirá tu partida guardada.'),
}


def indice_del_capitulo_actual(filas):
    """Qué capítulo debe salir primero en el banner de la portada.

    Por este orden: donde está el jugador ahora mismo, lo siguiente que puede
    empezar, o el primero de todos. Así, quien abre la portada se encuentra
    directamente con lo que le toca y no tiene que buscarlo con las flechas.

    Devuelve una posición dentro de la lista, no un número de capítulo: son
    cosas distintas en cuanto falte un capítulo por el medio.
    """
    for estado_buscado in (REPETIR, EMPEZAR):
        for posicion, fila in enumerate(filas):
            if fila['estado'] == estado_buscado:
                return posicion
    return 0


def estado_de_capitulos(usuario):
    """Devuelve la lista de capítulos con el estado que le toca a este usuario."""
    completados = dict(
        CapituloCompletado.objects
        .filter(usuario=usuario)
        .values_list('capitulo__numero', 'completado_en')
    )

    posicion = posicion_del_jugador(usuario, completados)

    # ¿Hay un capítulo empezado y sin terminar? Importa para bloquear lo que
    # venga después: mientras se repite uno, la historia está "atrasada" y no
    # tiene sentido poder saltar por delante de donde se está leyendo.
    #
    # Ojo, sólo cuenta la repetición OFICIAL. La relectura libre no toca
    # capitulo_en_curso, así que no bloquea nada: para eso está.
    partida = PartidaUsuario.objects.filter(usuario=usuario).first()
    hay_capitulo_a_medias = bool(partida and partida.capitulo_en_curso)

    filas = []
    # El primer capítulo nunca está bloqueado: no hay ninguno antes que terminar.
    anterior_terminado = True

    for capitulo in Capitulo.objects.all():
        ya_jugado = capitulo.numero in completados
        por_repeticion = False

        if not capitulo.publicado:
            estado = PROXIMAMENTE
        elif ya_jugado and capitulo.numero == posicion:
            # Donde está ahora mismo.
            estado = REPETIR
        elif ya_jugado and posicion is not None and capitulo.numero < posicion:
            # Ya jugado y por detrás: queda atrás, se pinta pálido.
            estado = JUGADO
        elif (hay_capitulo_a_medias and posicion is not None
                and capitulo.numero > posicion):
            # Se está repitiendo un capítulo anterior y este viene después:
            # se cierra hasta que aquel termine.
            #
            # Antes se ofrecía como "empezar", porque ya se había jugado. Pero
            # eso permitía dejar una repetición a medias y saltar por delante,
            # y la partida guardada es una sola: al hacerlo, lo que quedaba de
            # la repetición se perdía sin avisar.
            estado = BLOQUEADO
            por_repeticion = True
        elif anterior_terminado or ya_jugado:
            # Por delante: da igual que lo jugara en su día, se ofrece como
            # el siguiente paso normal.
            estado = EMPEZAR
        else:
            estado = BLOQUEADO

        filas.append({
            'numero': capitulo.numero,
            'titulo': capitulo.traducido('titulo'),
            'etiqueta_renpy': capitulo.etiqueta_renpy,
            'estado': estado,
            'texto_boton': TEXTO_BOTON[estado],
            # La descripción del capítulo, si la tiene. El aviso de que está
            # cerrado por una repetición a medias va siempre por delante:
            # sin él, el jugador no sabría por qué no puede abrirlo.
            'texto_banner': (TEXTO_BANNER_REPETICION if por_repeticion
                             else capitulo.traducido('descripcion')
                             or TEXTO_BANNER[estado]),
            # Para que la tarjeta pueda decir por qué está cerrado.
            'bloqueado_por_repeticion': por_repeticion,
            # ¿Se puede releer sin tocar la partida?
            #
            # Hace falta haberlo terminado (de algo no jugado no hay nada que
            # releer) y que ahora mismo esté abierto. Lo segundo importa
            # porque, mientras se repite un capítulo anterior, los siguientes
            # se cierran: ofrecer ahí un botón de releer era enseñar algo
            # pulsable que luego devolvía a la lista sin explicar nada.
            'permite_libre': (ya_jugado
                              and estado not in (BLOQUEADO, PROXIMAMENTE)),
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
