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

    # ----------------------------------------------------------------- #
    # Capítulos
    #
    # La web manda el capítulo a jugar en la URL del iframe, y
    # sync_partida.js lo deja en window.CAPITULO_PEDIDO antes de que
    # arranque el motor. Aquí se lee de vuelta.
    # ----------------------------------------------------------------- #

    def capitulo_pedido():
        """Número de capítulo que pide la web, o None si no pide ninguno.

        Fuera del navegador (por ejemplo al probar desde el launcher de
        Ren'Py) no hay JavaScript, así que devuelve None y el juego se
        comporta como siempre.
        """
        if not renpy.emscripten:
            return None

        try:
            import emscripten
            valor = emscripten.run_script_string("window.CAPITULO_PEDIDO || ''")
            return int(valor) if valor.strip() else None
        except Exception as error:
            registrar("No se ha podido leer el capitulo pedido: %s" % error)
            return None

    def olvidar_capitulo_pedido():
        """Vacía la petición: se consume una sola vez.

        Si no se borrase, cualquier reinicio del motor volvería a saltar al
        mismo capítulo una y otra vez.
        """
        if not renpy.emscripten:
            return
        try:
            import emscripten
            emscripten.run_script("window.CAPITULO_PEDIDO = ''")
        except Exception as error:
            registrar("No se ha podido olvidar el capitulo pedido: %s" % error)

    def nombre_del_jugador():
        """El nombre que el jugador tiene puesto en su Perfil de la web.

        OJO: no es el nombre de la cuenta. El de la cuenta es con el que inicia
        sesión y no se puede cambiar; éste es el que se pone en /perfil/ y sí.

        La página lo deja escrito en window.PERFIL_JUGADOR antes de crear el
        iframe (ver juego_app/templates/juego_app/index.html), así que aquí sólo
        hay que leerlo. Se mira en window.parent porque el guion corre dentro
        del iframe y el dato lo pone la página de fuera; las dos son del mismo
        origen, así que se pueden leer entre ellas.

        Fuera del navegador (probando desde el launcher de Ren'Py) no hay web
        que preguntar, así que devuelve un nombre de relleno y el juego se
        puede seguir probando igual.
        """
        if not renpy.emscripten:
            return "Jugador"

        try:
            import emscripten
            nombre = emscripten.run_script_string(
                "(window.parent && window.parent.PERFIL_JUGADOR &&"
                " window.parent.PERFIL_JUGADOR.nombre) || ''"
            )
            return nombre.strip() or "Jugador"
        except Exception as error:
            registrar("No se ha podido leer el nombre del jugador: %s" % error)
            return "Jugador"

    def _refrescar_nombre_del_jugador():
        """Vuelve a leer el nombre al cargar una partida.

        Sin esto, quien cambiase su nombre en el Perfil y retomase una partida
        guardada seguiría viendo el nombre viejo: el valor se habría quedado
        congelado dentro del guardado.
        """
        store.jugador = nombre_del_jugador()

    # init -1600 deja la lista creada mucho antes que este bloque, así que
    # añadirse aquí es seguro (ver renpy/common/00start.rpy).
    config.after_load_callbacks.append(_refrescar_nombre_del_jugador)

    def terminar_capitulo(numero):
        """Avisa a la web de que este capítulo ha quedado completado.

        La web lo apunta en la cuenta y después lleva al jugador a la
        sección de capítulos (ver marcarCapituloTerminado en
        sync_partida.js).
        """
        registrar("Capitulo %d terminado" % numero)
        if not renpy.emscripten:
            return
        try:
            import emscripten
            emscripten.run_script("window.marcarCapituloTerminado(%d)" % numero)
        except Exception as error:
            registrar("No se ha podido avisar del capitulo: %s" % error)


# Nombre con el que el juego se dirige al jugador. El "default" hace que
# exista siempre, incluso al cargar una partida guardada antes de que este
# cambio existiera; el valor bueno lo pone cada capítulo al empezar.
default jugador = "Jugador"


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
        #
        # Pero si el jugador ha pulsado un capítulo concreto en la sección
        # de la web, eso manda sobre el autoguardado: no se continúa nada,
        # se empieza ese capítulo. El salto en sí se hace en "start", nunca
        # aquí (ver el aviso de arriba sobre el contexto del menú).
        _capitulo_web = capitulo_pedido()

        if _capitulo_web is not None:
            registrar("La web pide empezar el capitulo %d" % _capitulo_web)
            _ranura_continuar, _descarte = None, None
        else:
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


# Ren'Py llega aquí desde main_menu, ya en el contexto del juego: éste es el
# único sitio desde el que se puede saltar a un capítulo sin estropear los
# autoguardados.
label start:
    python:
        _numero = capitulo_pedido()
        _etiqueta = None

        if _numero is not None:
            _candidata = "capitulo_%d" % _numero
            if renpy.has_label(_candidata):
                _etiqueta = _candidata
            else:
                registrar("No existe la etiqueta %s" % _candidata)
            # Se consume la petición para que un reinicio no vuelva a saltar.
            olvidar_capitulo_pedido()

    if _etiqueta:
        $ registrar("Empezando %s" % _etiqueta)
        jump expression _etiqueta

    # Sin capítulo pedido y sin partida que continuar: por el principio.
    jump capitulo_1
