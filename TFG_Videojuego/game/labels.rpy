#Regreso a la pantalla de capítulos:
label volver_a_capitulos:

    "Volviendo a la lista de capítulos..."

    return

# Capítulo 1 ----> Tutorial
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

    return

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

# Pregunta si hace falta tutorial. Se llama con "call", así que termina con
# "return" para devolver el control a quien la llamó: fase_tutorial, que sigue
# justo por donde se quedó.
#
# Las dos ramas del menú acaban en el mismo sitio, ese "return" del final: la
# de abajo directamente, y la de arriba después de contar el tutorial entero.
label pregunta_tutorial:

    menu:
        "Sí, no tengo ni idea de qué voy a encontrarme (INICIAR TUTORIAL)":
            "No pasa nada. ¡Ahora mismo te explico de qué va todo!"
            $ tutorial = True
            # Otro "call": el tutorial se cuenta entero y, cuando termina, la
            # ejecución vuelve aquí, al final de esta rama del menú.
            call iniciar_tutorial

        "No, ya he probado otros antes (SALTAR TUTORIAL)":
            $ tutorial = False
            "¡Entendido! Pues entonces... ¡A disfrutar de la historia! <3"

    return

# Capítulo 1 ---> Historia