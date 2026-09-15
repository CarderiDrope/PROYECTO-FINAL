init python:

    def registrar(mensaje):
        """Deja constancia de lo que hace el arranque de la partida.

        En la web escribe en la consola del navegador (F12), que es donde se
        puede ver sin molestar al jugador: no se usa print() porque en la
        build web la salida estándar se pinta además encima del juego.
        """
        mensaje = "[partida] %s" % mensaje
        try:
            if renpy.emscripten:
                import emscripten, json
                emscripten.run_script("console.log(%s)" % json.dumps(mensaje))
            else:
                print(mensaje)
        except Exception:
            pass

    def firma_del_guion():
        """Huella de todos los ficheros del guión ya compilados.

        Ren'Py la calcula sumando el digest de cada fichero del script, así
        que cambia en cuanto se toca cualquier .rpy y se vuelve a compilar.
        El propio motor la usa para validar su caché de pantallas, o sea que
        es estable entre ejecuciones de una misma build.
        """
        return renpy.game.script.digest.hexdigest()

    def anotar_firma_del_guion(datos):
        """Graba la firma dentro de los metadatos de cada guardado."""
        datos["_firma_guion"] = firma_del_guion()

    # A partir de aquí, todo guardado lleva anotada la versión del guión con
    # la que se hizo. Los guardados anteriores a este cambio no la llevan, y
    # por eso se descartarán solos.
    config.save_json_callbacks.append(anotar_firma_del_guion)

    # Con config.autosave_slots = 1 (ver options.rpy), Ren'Py sobrescribe
    # siempre esta misma ranura y no crea ninguna más.
    RANURA_AUTOGUARDADO = "auto-1"

    def limpiar_ranuras_sobrantes():
        """Deja el directorio de guardado con una única ranura.

        Las builds anteriores usaban las 10 ranuras que Ren'Py trae por
        defecto, así que puede haber auto-2, auto-5... de antes. Se borran
        para que no se acumulen ni viajen al servidor en cada subida.
        """
        borradas = []

        for ranura in renpy.list_saved_games(regexp=r"auto-\d+", fast=True):
            if ranura == RANURA_AUTOGUARDADO:
                continue
            try:
                renpy.unlink_save(ranura)
                borradas.append(ranura)
            except Exception:
                pass

        return borradas

    def elegir_autoguardado():
        """Devuelve (ranura, motivo_de_descarte) para continuar la partida.

        Sólo se mira "auto-1". No se ordena por fecha de fichero a propósito:
        la página web reescribe el directorio entero al restaurar la partida,
        así que todas las ranuras acaban con la misma marca de tiempo y el
        orden real se pierde. Mirar la fecha hacía que cada recarga eligiese
        una ranura distinta y la partida apareciese en un punto diferente.

        Se descarta cualquier guardado hecho con otra versión del guión:
        intentar cargarlo dejaría al motor sin ningún punto al que volver, y
        ese fallo se produce dentro del rollback, donde ya no hay forma de
        recogerlo (el juego se caería con "The game exited unexpectedly").
        """
        try:
            datos = renpy.slot_json(RANURA_AUTOGUARDADO)
        except Exception as error:
            return None, "%s: metadatos ilegibles (%s)" % (RANURA_AUTOGUARDADO, error)

        if not datos:
            return None, None     # No hay partida guardada: jugador nuevo.

        if datos.get("_firma_guion") != firma_del_guion():
            return None, "%s: hecho con otra version del guion" % RANURA_AUTOGUARDADO

        return RANURA_AUTOGUARDADO, None


# Ren'Py llama a esta etiqueta en lugar de mostrar el menú principal, que en
# esta build está desactivado. Aquí se decide si el jugador continúa su
# partida o empieza una nueva.
#
# CUIDADO CON DOS COSAS, que son la causa de que el autoguardado no
# funcionase hasta ahora:
#
#   1. Esta etiqueta NO se ejecuta en el contexto del juego, sino en el del
#      menú. Lo dice el propio Ren'Py en renpy/common/00start.rpy:
#      "Let the user completely override the main menu. (But please note it
#      still lives in the menu context, rather than the game context.)"
#
#   2. Justo antes de llegar aquí, el motor ha ejecutado
#      renpy.block_rollback(purge=True), que vacía y bloquea el historial de
#      rollback de ese contexto.
#
# Por eso NO se puede terminar con "jump start": el juego entero se jugaría
# dentro del contexto del menú, sin historial, y todos los autoguardados
# saldrían inservibles (al recargarlos, renpy.load falla con "Could not load
# the game"). Hay que terminar con "return": Ren'Py retoma entonces
# _invoke_main_menu, marca un checkpoint y salta a "start" ya en el contexto
# bueno, que es el que sí sabe guardarse y recuperarse.
label main_menu:
    python:
        # La página web ya ha volcado en el directorio de guardado el
        # progreso que la cuenta tenía en el servidor; de eso se encarga
        # sync_partida.js antes de arrancar el motor.
        _ranura_continuar, _descarte = elegir_autoguardado()

        if _descarte:
            registrar("Autoguardado descartado -> %s" % _descarte)

        # Se hace después de elegir, para no borrar la ranura que se va a
        # cargar si viniera de una build antigua.
        for _sobrante in limpiar_ranuras_sobrantes():
            registrar("Ranura sobrante borrada -> %s" % _sobrante)

    if _ranura_continuar:
        python:
            # Cargar desde el contexto del menú es exactamente lo que hace el
            # botón "Cargar" de cualquier juego de Ren'Py, así que es
            # correcto. Cuando funciona, renpy.load no devuelve el control:
            # lo comunica lanzando una excepción que hereda de BaseException,
            # de ahí que este "except Exception" deje pasar la carga buena y
            # sólo recoja los fallos de verdad.
            registrar("Continuando la partida desde %s" % _ranura_continuar)
            try:
                renpy.load(_ranura_continuar)
            except Exception as _error:
                registrar("No se ha podido cargar %s: %s" % (_ranura_continuar, _error))

    # Sin guardado aprovechable. Al volver, Ren'Py salta a "start" por su
    # cuenta y la historia empieza desde el principio.
    $ registrar("Sin guardado aprovechable: empieza una partida nueva.")
    return


label start:
    python:
        # En Ren'Py web, las variables persistent SÍ persisten entre recargas de página
        # porque el motor mapea el directorio de saves al almacenamiento del navegador.
        try:
            # Asignamos un valor por defecto si no existe
            if getattr(persistent, 'fase_juego', 0) > 0:
                debe_avanzar = True
            else:
                debe_avanzar = False
        except:
            debe_avanzar = False

    if debe_avanzar:
        jump end
    else:
        jump inicio
