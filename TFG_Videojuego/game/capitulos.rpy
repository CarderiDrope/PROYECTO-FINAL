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


label capitulo_1:

    # Fondo de la bienvenida y el tutorial. Se queda hasta que capi_1 pone
    # el primer escenario de la historia.
    scene bg fondo_negro

    # Se lee al empezar el capítulo, no una sola vez al arrancar el juego: así
    # basta con volver a entrar para que un cambio en el Perfil se note.
    $ jugador = nombre_del_jugador()

    # "call" y no "jump": call vuelve aquí cuando fase_tutorial termina, así
    # que el capítulo puede seguir y acabar como es debido. Con jump no se
    # vuelve nunca, y nada de lo que hay debajo llegaría a ejecutarse: el
    # capítulo no se daría por terminado y la web no se enteraría.
    call fase_tutorial

    "CAPÍTULO 1: La llegada"

    call capi_1

    $ terminar_capitulo(1)
    jump volver_a_capitulos


label capitulo_2:

    scene bg wallpaper

    $ jugador = nombre_del_jugador()

    "CAPÍTULO 2: El compañero"
    call capi_2

    $ terminar_capitulo(2)
    jump volver_a_capitulos


