# ============================================================================
# Todas las variables del juego, en un solo sitio.
#
# Van con "default", NO con "$".
#
# Un "$" suelto en un fichero, fuera de toda etiqueta, es una sentencia
# normal: sólo se ejecuta si el juego llega hasta ella, y a un fichero como
# éste no llega nadie, porque no hay ninguna etiqueta a la que saltar. Así se
# perdía "respuesta", que no llegaba a crearse nunca y tumbaba el juego con
# "name 'respuesta' is not defined". Ren'Py avisa de eso en el informe de
# lint, en el apartado "Unreachable Statements".
#
# "default" es otra cosa: no es una asignación, es una declaración. Ren'Py la
# ejecuta al empezar la partida, antes de la primera línea de la historia, y
# también al cargar un guardado que se hiciera antes de que la variable
# existiera. Es justo lo que hace falta aquí.
#
# Dentro del diálogo, para CAMBIARLE el valor a una de éstas se usa "$":
#   $ respuesta += 1
#
# Y una regla que cuesta cara olvidar: poner DOS "default" de la misma
# variable hace que el juego ni siquiera arranque. Si vas a añadir una,
# comprueba antes que no esté ya aquí.
# ============================================================================


# --- La historia ---------------------------------------------------------- #

# ¿Ha visto ya el tutorial este jugador?
#
# De momento sólo se apunta; más adelante sirve para no repetir la explicación
# a quien ya la ha visto.
default tutorial = False

# Cuántas veces ha rechazado el jugador quedarse en el piso (capítulo 1).
# A la primera, Liam insiste; a la segunda, se va de verdad.
default respuesta = 0


# --- El jugador ----------------------------------------------------------- #

# Nombre con el que el juego se dirige al jugador.
#
# Es el del Perfil de la web, no el de la cuenta. El "default" hace que exista
# siempre, incluso al cargar una partida guardada antes de que esto existiera;
# el valor bueno lo pone cada capítulo al empezar, leyéndolo de la web (ver
# nombre_del_jugador en script.rpy).
default jugador = "Jugador"


# --- Fontanería interna --------------------------------------------------- #

# En qué capítulo está la partida.
#
# No hay que tocarla a mano ni acordarse de ponerla al escribir un capítulo
# nuevo: se apunta sola cada vez que el juego entra en una etiqueta
# "capitulo_N" (ver el enganche a config.label_callbacks en guardado.rpy).
#
# Viaja dentro de cada guardado, y es lo que permite saber si el capítulo que
# el jugador tenía a medias ha cambiado desde entonces.
default capitulo_en_juego = None


# --- Preferencias de Ren'Py ----------------------------------------------- #
#
# Éstas venían en options.rpy, que es donde las pone la plantilla de Ren'Py.
# Están aquí para que no haya que buscar las variables en tres ficheros.
#
# OJO si algún día regeneras options.rpy desde una plantilla nueva: traería
# otra vez estas dos líneas, habría dos "default" de lo mismo y el juego no
# arrancaría. Habría que borrarlas de allí.

# Velocidad del texto. 0 significa instantáneo; cualquier otro número son los
# caracteres por segundo que se van mostrando.
default preferences.text_cps = 0

# Espera del auto-avance, cuando está activado. Números más grandes esperan
# más. El rango válido es 0-30.
default preferences.afm_time = 15


# --- Interfaz ------------------------------------------------------------- #

# ¿Se enseña el menú rápido de la esquina?
#
# En esta build sólo existe la versión táctil, y está vacía a propósito: el
# jugador no debe tener controles de guardar, cargar ni saltar (ver
# bloqueos.rpy y la pantalla quick_menu de screens.rpy).
default quick_menu = True

#imagenes:
image bg paisaje_ext1 = "paisaje_ext1.png"
image bg paisaje_ext2 = "paisaje_ext2.jpg"
image bg ciudad = "city.jpg"
image bg tienda_interior = "tienda_interior.jpg"
image bg dormitorio = "bedroom.jpg"

#personajes:
# Cochero.png mide 1000x1400 y la pantalla 1080 de alto: sin reducirla se
# cortaba la cabeza. Al 75 % queda en 750x1050.
image cochero = Transform("Cochero.png", zoom=0.75)
image tioGlen = Transform("tio.png", zoom=0.75 )
image compi = Transform("compa.png", zoom=0.75)