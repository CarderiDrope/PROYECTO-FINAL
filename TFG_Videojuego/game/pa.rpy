# ============================================================================
# PA (Puntos de Acción)
#
# Cobra 1 PA cada vez que la historia avanza de verdad.
#
# Por qué esto vive aquí y no en el JavaScript de la web
# ------------------------------------------------------
# La primera versión cobraba desde fuera del motor, contando los clics que
# caían sobre el juego. Eso no podía funcionar bien: desde el navegador no hay
# forma de saber si un clic ha hecho avanzar algo. Cuando había una pregunta en
# pantalla y el jugador clicaba fuera de los botones, o se entretenía mirando el
# escenario, o se le escapaba un clic antes de responder, la web le cobraba
# igual aunque no hubiera pasado nada.
#
# Ren'Py sí lo sabe, porque es quien decide cuándo se muestra una línea nueva.
# Así que el cobro se hace desde aquí y el navegador se limita a llevar la
# cuenta.
#
# Qué cuenta como avanzar
# -----------------------
# Dos cosas, y las dos son decisiones del jugador:
#
#   1. Despachar una línea de diálogo, o sea darla por leída y pasar a lo
#      siguiente. De eso se encarga este fichero.
#   2. Elegir una respuesta en un menú. De eso se encarga la pantalla "choice"
#      de screens.rpy, que llama a pa_cobrar() desde el botón.
#
# El diálogo se cobra al DESPACHARLO y no al mostrarlo, que es una diferencia
# importante: la primera línea de un capítulo aparece sola, sin que nadie haya
# tocado nada, así que cobrarla al mostrarse robaba 1 PA nada más cargar la
# pantalla. Al cobrar al despacharla, el jugador sólo paga por lo que decide.
#
# Entre las dos reglas sale exactamente 1 PA por clic útil, y ninguno por los
# demás. Y no se solapan: el clic que elige una respuesta paga el menú, y el
# clic siguiente paga la línea que venga detrás.
#
#   - Abrir el capítulo, antes de tocar nada           -> 0 PA
#   - Clic para pasar de línea                          -> 1 PA
#   - Clic en una respuesta                             -> 1 PA
#   - Clic en el escenario durante una pregunta         -> 0 PA
#   - Clic perdido antes de responder                   -> 0 PA
#
# Fuera del navegador (probando desde el launcher de Ren'Py) no hay web a la
# que cobrar, así que no se cobra nada y el juego se comporta como siempre.
# ============================================================================

init -10 python:

    def pa_cobrar(cantidad=1):
        """Le pide a la web que descuente PA.

        La llaman dos sitios: el aviso de diálogo de más abajo, y la pantalla
        "choice" de screens.rpy cuando el jugador pulsa una respuesta.

        El descuento de verdad lo hace el servidor: esto sólo avisa. Si la
        llamada falla (por ejemplo porque el guion de la web todavía no se ha
        cargado), el juego sigue como si nada. Quedarse sin cobrar un PA suelto
        es infinitamente preferible a que el juego se pare con un error en
        mitad de una escena.
        """
        if not renpy.emscripten:
            return

        try:
            import emscripten
            # El "&&" es importante: si window.pa_cobrar todavía no existiera,
            # llamarla a secas daría un error de JavaScript en la consola en
            # cada línea de diálogo.
            emscripten.run_script(
                "window.pa_cobrar && window.pa_cobrar(%d)" % int(cantidad)
            )
        except Exception as error:
            registrar("No se ha podido cobrar el PA: %s" % error)

    def _pa_al_despachar_dialogo(evento, **kwargs):
        """Se ejecuta en cada paso de cada línea de diálogo.

        Ren'Py llama a este tipo de función varias veces por línea ("begin",
        "show", "slow_done", "end"...). Interesa únicamente "end", que Ren'Py
        emite cuando la línea ya se ha despachado, después de que el jugador
        haya hecho clic (ver renpy/character.py, donde callback("end") va
        detrás del bucle de pausas y del checkpoint).

        Cobrar en "begin" era lo que descontaba un PA al abrir el capítulo: esa
        primera línea se muestra sola, sin que el jugador haya tocado nada.
        """
        if evento == "end":
            pa_cobrar(1)

    # A partir de aquí, toda línea de todo personaje pasa por la función de
    # arriba. Vale también para la narración (el "narrator" de Ren'Py es un
    # personaje más), así que no hace falta acordarse de nada al escribir la
    # historia: se cobra sola.
    config.all_character_callbacks.append(_pa_al_despachar_dialogo)
