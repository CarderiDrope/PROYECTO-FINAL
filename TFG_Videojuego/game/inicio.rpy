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


# ¿Ha visto ya el tutorial este jugador?
#
# "default" declara la variable UNA sola vez, al arrancar la partida. No es
# una asignación: dentro del diálogo, para cambiarle el valor se usa
# "$ tutorial = ...". Poner dos "default" de la misma variable hace que el
# juego ni siquiera arranque.
#
# De momento sólo se apunta; más adelante sirve para no repetir la explicación
# a quien ya la ha visto.
default tutorial = False


label capitulo_1:

    scene bg wallpaper

    # Se lee al empezar el capítulo, no una sola vez al arrancar el juego: así
    # basta con volver a entrar para que un cambio en el Perfil se note.
    $ jugador = nombre_del_jugador()

    # "call" y no "jump": call vuelve aquí cuando fase_tutorial termina, así
    # que el capítulo puede seguir y acabar como es debido. Con jump no se
    # vuelve nunca, y nada de lo que hay debajo llegaría a ejecutarse: el
    # capítulo no se daría por terminado y la web no se enteraría.
    call fase_tutorial

    "CAPÍTULO 1: La llegada"

    $ terminar_capitulo(1)
    jump volver_a_capitulos


label fase_tutorial:
    # --- Diálogo de prueba del nombre de Perfil -------------------------
    # El !q escapa los corchetes y llaves por si algún día el Perfil admitiera
    # esos caracteres: sin él, un nombre con "[" se comería lo que viniera
    # detrás, porque es lo que Ren'Py usa para interpolar.
    "Hola, [jugador!q]. ¡Bienvenido a mi TFG!"
    "Ese nombre no es el de tu cuenta: es el que has puesto en tu Perfil."
    "Cámbialo ahí, vuelve a entrar a jugar, y esta línea te llamará de otra forma."
    # --- Fin del diálogo de prueba --------------------------------------

    "¿Esta es tu primera vez jugando a una Visual Novel?"

    # Otro "call" por lo mismo: cuando el jugador conteste, la ejecución
    # vuelve justo aquí debajo.
    call pregunta_tutorial

    # Imprescindible, y por el mismo motivo que en las demás: sin este
    # "return" la ejecución seguiría cayendo hacia abajo y entraría otra vez
    # en pregunta_tutorial, así que la pregunta del tutorial saldría dos
    # veces seguidas.
    return


# Pregunta si hace falta tutorial. Se llama con "call", así que termina con
# "return" para devolver el control a quien la llamó.
label pregunta_tutorial:

    menu:
        "Sí, no tengo ni idea de qué voy a encontrarme (INICIAR TUTORIAL)":
            "No pasa nada. ¡Ahora mismo te explico de qué va todo!"
            $ tutorial = True
            call iniciar_tutorial

        "No, ya he probado otros antes (SALTAR TUTORIAL)":
            $ tutorial = False
            "¡Entendido! Pues entonces... ¡A disfrutar de la historia! <3"

    return

# El tutorial. También se llama con "call".
#
# El "return" del final es imprescindible: sin él, al acabar el texto la
# ejecución seguiría hacia abajo y se metería en el capítulo 2 por su cuenta,
# dejando el capítulo 1 sin terminar.
label iniciar_tutorial:

    "Una Visual Novel es un juego de historia interactiva, donde tú eliges qué camino seguir."
    "Cada vez que hagas clic en la pantalla, el diálogo que tienes aquí debajo irá cambiando a otro nuevo."
    
    "Solo podrás avanzar en la historia si tienes PAs (Puntos de Acción) en tu cuenta, así que si te quedas sin ellos no podrás continuar."
    "Los PA se obtienen iniciando sesión por primera vez cada día, o comprando en la tienda (aunque la tienda ahora mismo no es funcional :p)"
    "De todas formas, como la idea es que se pueda jugar y probar el juego en sus distintos estados, temporalmente se pueden modificar los PA de cada cuenta haciendo clic encima e introduciendo el número que nos interese."
    "De esta manera no tendrás que esperar 24h a tener más PAs y podrás comprobar qué mensaje sale si los pones a 0."
    
    "A veces verás eventos donde deberás seleccionar una respuesta de entre varias."
    "¡Atento a eso! Ahí es donde tu historia empezará a cambiar. Pues, dependiendo de qué respondas, desencadenarás distintos eventos y reacciones."
    "Lo bueno es que si no te gusta la dirección que has tomado con tus decisiones, ¡puedes rehacer el capítulo desde cero!"
    "Eso borrará tus datos de guardado, pero podrás cambiar el juego y tomar otra senda."
    "Otra opción que te puede interesar es la de releer el capítulo."
    "Te permitirá jugarlo entero sin gastar PAs y podrás ver qué pasaba al seleccionar las otras respuestas, ¡y lo mejor es que no sobrescribirá tu partida principal!"

    "¡Con esto ya tienes la información suficiente para empezar a jugar!"
    "¿Te ha quedado alguna duda? ¿Quieres que lo vuelva a explicar todo?"

    menu:
        "No, gracias. Con esto voy bien (INICIAR HISTORIA)":
            "¡Perfecto! Pues entonces... ¡A disfrutar de la historia! <3"
            $ tutorial = False

        "Sí, por favor. Quiero que me lo expliques otra vez (REINICIAR TUTORIAL)":
            "¡Claro! No hay problema. ¡Vamos a ello!"
            # Vuelve al principio de esta misma etiqueta. El "call" que trajo
            # hasta aquí sigue en pie, así que el "return" de abajo seguirá
            # devolviendo al sitio correcto cuando por fin se salga.
            jump iniciar_tutorial

    return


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
