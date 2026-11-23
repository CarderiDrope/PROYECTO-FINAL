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

    # La huella que decide si un guardado sigue sirviendo ya no se calcula
    # aquí: vive en guardado.rpy, y es por capítulo en vez de global. Antes se
    # usaba renpy.game.script.digest, que cambia al tocar CUALQUIER .rpy, así
    # que cada build borraba el progreso de todas las cuentas aunque el cambio
    # fuese un color de la interfaz.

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
        """Devuelve (ranura, motivo_de_descarte, a_compensar).

        Sólo se mira "auto-1". No se ordena por fecha de fichero a propósito:
        la página web reescribe el directorio entero al restaurar la partida,
        así que todas las ranuras acaban con la misma marca de tiempo y el
        orden real se pierde. Mirar la fecha hacía que cada recarga eligiese
        una ranura distinta y la partida apareciese en un punto diferente.

        Un guardado se descarta cuando ha cambiado el capítulo en el que
        estaba, y sólo entonces. Intentar cargar uno que ya no encaja con el
        guion dejaría al motor sin ningún punto al que volver, y ese fallo se
        produce dentro del rollback, donde ya no hay forma de recogerlo: el
        juego se caería con "The game exited unexpectedly".

        El tercer valor es (capitulo, firma) cuando al jugador se le obliga a
        rehacer un capítulo, para que la web le abone la compensación. Es None
        cuando no hay nada que compensar.
        """
        try:
            datos = renpy.slot_json(RANURA_AUTOGUARDADO)
        except Exception as error:
            return None, "metadatos ilegibles (%s)" % error, None

        if not datos:
            return None, None, None     # No hay partida guardada: jugador nuevo.

        if "_firma_capitulo" not in datos:
            # Guardado de una build anterior a este sistema. No se sabe por qué
            # capítulo iba, así que se deja que lo decida la web, que sí lo
            # tiene apuntado en la cuenta.
            return None, "hecho con una build anterior", (None, None)

        numero = datos.get("_capitulo")
        guardada = datos.get("_firma_capitulo")
        actual = firma_de_capitulo(numero)

        if actual is None:
            return None, "el capitulo %s ya no existe" % numero, (numero, guardada)

        if guardada != actual:
            return None, "el capitulo %s ha cambiado" % numero, (numero, guardada)

        return RANURA_AUTOGUARDADO, None, None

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

    def descubrir(clave):
        """Desbloquea en la biblioteca de la web la ficha con esa clave.

        Se pone en el guion justo en la escena donde la protagonista descubre
        el lugar (o conoce al personaje...), por ejemplo:

            scene bg ciudad
            $ descubrir("barrio_principal")

        La clave es la que tiene la ficha en el panel de administración. Se
        puede llamar tantas veces como se quiera: al repetir el capítulo se
        vuelve a pasar por aquí, y la web sólo la apunta la primera vez. En
        una relectura libre no se apunta nada (lo corta sync_partida.js).
        """
        registrar("Ficha descubierta: %s" % clave)
        if not renpy.emscripten:
            return
        try:
            import emscripten, json
            emscripten.run_script(
                "window.descubrirEnBiblioteca && window.descubrirEnBiblioteca(%s)"
                % json.dumps(clave))
        except Exception as error:
            registrar("No se ha podido avisar de la ficha: %s" % error)

    def aprecio(personaje, puntos, decision):
        """Suma (o resta) puntos al Love-o-metro de un personaje.

        Se pone en la respuesta de un menú que le guste (o no) a alguien:

            label estupenda:
                $ aprecio("tio_glen", 5, "glen_cuarto")

        - personaje: la clave de su ficha en la biblioteca ("tio_glen").
        - puntos: +5, -5... Puede acabar por debajo de cero.
        - decision: un nombre para ESA pregunta, el mismo en todas sus
          respuestas. Así, si se repite el capítulo y se elige otra cosa, la
          web cambia los puntos en vez de sumarlos otra vez.

        Lo lleva también la variable love_o_metro (variables.rpy), dentro de
        la partida; el que se ve en la biblioteca es el de la web. En una
        relectura libre no se apunta nada (lo corta sync_partida.js).
        """
        store.love_o_metro[personaje] = store.love_o_metro.get(personaje, 0) + puntos
        registrar("Love-o-metro: %s %+d (%s) -> %d"
                  % (personaje, puntos, decision, store.love_o_metro[personaje]))
        if not renpy.emscripten:
            return
        try:
            import emscripten, json
            emscripten.run_script(
                "window.cambiarAprecio && window.cambiarAprecio(%s, %s, %d)"
                % (json.dumps(personaje), json.dumps(decision), int(puntos)))
        except Exception as error:
            registrar("No se ha podido avisar del aprecio: %s" % error)

    def _avisar_inventario(funcion, clave):
        if not renpy.emscripten:
            return
        try:
            import emscripten, json
            emscripten.run_script(
                "window.%s && window.%s(%s)" % (funcion, funcion, json.dumps(clave)))
        except Exception as error:
            registrar("No se ha podido avisar del objeto: %s" % error)

    def coger(clave):
        """Mete en el inventario de la web el objeto con esa clave.

        Para los objetos que se consiguen en una escena concreta (en el admin,
        "se coge en una escena"), por ejemplo cuando un personaje los da:

            "Glen le tendió una llave de hierro pequeña."
            $ coger("llave_arcon")

        Se puede llamar de más: la web sólo lo apunta una vez.
        """
        registrar("Objeto cogido: %s" % clave)
        _avisar_inventario("cogerObjeto", clave)

    def gastar(clave):
        """Marca como usado el objeto con esa clave: sale en gris.

            "Guardó lo que llevaba en su bolsa dentro del arcón."
            $ gastar("hatillo")

        Se puede llamar de más: si ya estaba gastado, no pasa nada.
        """
        registrar("Objeto gastado: %s" % clave)
        _avisar_inventario("gastarObjeto", clave)


# El nombre con el que el juego se dirige al jugador es "jugador".
# Su "default" vive ahora en variables.rpy, con todos los demas.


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
        # Lo primero: contarle a la web con qué versión de cada capítulo
        # está jugando. Así puede avisar al jugador de que hay cambios en
        # alguno que ya terminó, sin esperar a que vuelva a entrar en él.
        informar_de_las_firmas()

        _capitulo_web = capitulo_pedido()

        if _capitulo_web is not None:
            registrar("La web pide empezar el capitulo %d" % _capitulo_web)
            _ranura_continuar, _descarte, _compensar = None, None, None
        else:
            _ranura_continuar, _descarte, _compensar = elegir_autoguardado()

        if _descarte:
            registrar("Autoguardado descartado -> %s" % _descarte)

        # Al jugador se le ha ido el progreso porque hemos tocado el capítulo
        # que tenía a medias. La web le abona los PA de compensación; sólo los
        # da una vez por capítulo y versión, así que pedirlo de más no regala
        # nada.
        if _compensar is not None:
            pedir_bonificacion(_compensar[0], _compensar[1])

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
