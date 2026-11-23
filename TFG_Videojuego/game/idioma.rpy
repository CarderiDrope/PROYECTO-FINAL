## Idioma del juego: el mismo que el de la web.
##
## La web se elige en ocho idiomas con las banderas de la barra de arriba. La
## página de Jugar deja el elegido en window.IDIOMA_JUEGO (ver
## juego_app/templates/juego_app/index.html), con el nombre que tiene aquí
## cada traducción (las carpetas de game/tl/): "english", "french",
## "portuguese", "german", "italian", "japanese" o "sindarin". Vacío es el
## español, el idioma original del guion.
##
## No hay forma de cambiar el idioma desde dentro del juego (sólo se usa el
## clic izquierdo): se cambia en la web, y al volver a entrar a jugar el juego
## ya sale en el nuevo.

init -10 python:

    IDIOMAS_DEL_JUEGO = (
        "english", "french", "portuguese", "german", "italian",
        "japanese", "sindarin",
    )

    def idioma_de_la_web():
        """El idioma elegido en la web, o None (español).

        Fuera del navegador (probando desde el launcher de Ren'Py) no hay web
        a la que preguntar: se juega en español, salvo que se pida otro con
        la variable de entorno RENPY_LANGUAGE.
        """
        if not renpy.emscripten:
            return None
        try:
            import emscripten
            idioma = emscripten.run_script_string(
                "(window.parent && window.parent.IDIOMA_JUEGO) || ''").strip()
        except Exception:
            return None
        return idioma if idioma in IDIOMAS_DEL_JUEGO else None

    def _aplicar_idioma_de_la_web():
        # Siempre, también para el español: si no, Ren'Py se quedaría con el
        # último idioma que tuviera apuntado en sus preferencias.
        renpy.change_language(idioma_de_la_web())

    # Al arrancar el juego y al cargar una partida (el idioma no va dentro
    # del guardado, así que hay que volver a ponerlo).
    config.start_callbacks.append(_aplicar_idioma_de_la_web)
    config.after_load_callbacks.append(_aplicar_idioma_de_la_web)

    # Y como idioma de arranque, para que ni el primer texto salga en otro.
    if renpy.emscripten:
        config.language = idioma_de_la_web()
