# ============================================================================
# La historia, partida en capítulos.
#
# Cada capítulo es una etiqueta "capitulo_N". El número N tiene que coincidir
# con el campo "numero" del modelo Capitulo de Django (juego_app/models.py),
# porque es el que viaja por la URL cuando el jugador pulsa un botón en la
# sección de capítulos de la web.
#
# Todos terminan igual: avisan con terminar_capitulo(N) y saltan a
# volver_a_capitulos. Ese aviso hace que la web apunte el capítulo en la
# cuenta y lleve al jugador de vuelta a la lista.
# ============================================================================

label capitulo_1:

    scene bg wallpaper

    # Se lee al empezar el capítulo, no una sola vez al arrancar el juego: así
    # basta con volver a entrar para que un cambio en el Perfil se note.
    $ jugador = nombre_del_jugador()

    # --- Diálogo de prueba del nombre de Perfil -------------------------
    # El !q escapa los corchetes y llaves por si algún día el Perfil admitiera
    # esos caracteres: sin él, un nombre con "[" se comería lo que viniera
    # detrás, porque es lo que Ren'Py usa para interpolar.
    "Hola, [jugador!q]. ¡Bienvenido a mi TFG!"
    "Ese nombre no es el de tu cuenta: es el que has puesto en tu Perfil."
    "Cámbialo ahí, vuelve a entrar a jugar, y esta línea te llamará de otra forma."
    # --- Fin del diálogo de prueba --------------------------------------

    "¿Esta es tu primera vez jugando a una Visual Novel?"

    menu:
        "Sí, no tengo ni idea de qué voy a encontrarme (INICIAR TUTORIAL)":
            "No pasa nada. ¡Ahora mismo te explico de qué va todo!"
            jump iniciar_tutorial

        "No, ya he probado otros antes (SALTAR TUTORIAL)":
            "¡Entendido! Pues entonces... ¡A disfrutar de la historia! <3"

    "Y hasta aquí el primer capítulo."

    $ terminar_capitulo(1)
    jump volver_a_capitulos

label iniciar_tutorial:
    "Una Visual Novel es un juego de historia interactiva, donde tú eliges qué camino seguir."
    "Cada vez que hagas clic en la pantalla, el diálogo que tienes aquí debajo irá cambiando a otro nuevo."
    "A veces verás eventos donde deberás seleccionar una respuesta de entre varias."
    "¡Atento a eso! Ahí es donde tu historia empezará a cambiar. Pues, dependiendo de qué respondas, desencadenarás distintos eventos y reacciones."
    "Lo bueno es que si no te gusta la dirección que has tomado con tus decisiones, ¡puedes rehacer el capítulo!"


label capitulo_2:

    scene bg wallpaper

    $ jugador = nombre_del_jugador()

    "Capítulo 2. Por aquí seguirá la historia."
    "De momento es corto, pero el capítulo ya funciona de principio a fin."

    $ terminar_capitulo(2)
    jump volver_a_capitulos


# Salida común de todos los capítulos.
#
# terminar_capitulo() ya le ha pedido al navegador que lleve al jugador a la
# sección de capítulos, y esa navegación ocurre en cuanto el servidor
# confirma. Esta línea sólo evita que la pantalla se quede en blanco durante
# ese instante. Fuera del navegador (probando desde el launcher de Ren'Py) no
# hay redirección: el jugador hace clic y el juego termina.
label volver_a_capitulos:

    "Volviendo a la lista de capítulos..."

    return
