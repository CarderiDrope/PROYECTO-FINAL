# ============================================================================
# Blindaje del progreso frente a las builds
#
# EL PROBLEMA
# -----------
# Un guardado de Ren'Py no es independiente del guion: por dentro apunta a las
# sentencias concretas por las que ha pasado la partida. Si el guion cambia,
# esas referencias pueden dejar de encontrarse, y entonces cargar la partida
# no da un error recogible: revienta dentro del rollback y el juego se cae con
# "The game exited unexpectedly".
#
# Para evitarlo, antes se guardaba la huella de TODO el guion
# (renpy.game.script.digest) y se descartaba el guardado si no coincidía. Era
# seguro, pero brutal: esa huella cambia al tocar cualquier .rpy, así que
# retocar un color en gui.rpy o un comentario en screens.rpy borraba el
# progreso de todas las cuentas. De ahí que cada build costase la partida.
#
# LA REGLA NUEVA
# --------------
# El progreso sólo se pierde si se ha tocado EL CAPÍTULO EN EL QUE ESTABA ESE
# jugador. Cambiar la interfaz, los estilos, la tienda o un capítulo distinto
# ya no le afecta. Y cuando sí se le obliga a rehacerlo, la web le abona 500
# PA por las molestias (ver pedir_bonificacion más abajo).
#
# POR QUÉ ESTO ES SEGURO
# ----------------------
# Ren'Py no identifica sus sentencias por el número de línea, sino por la
# terna (fichero, versión, serie), donde la serie es un contador por fichero
# que se reparte en orden de lectura. Consecuencias:
#
#   - Añadir o quitar COMENTARIOS y líneas en blanco no mueve ninguna serie,
#     así que no rompe ningún guardado. La huella tampoco cambia.
#   - Añadir o quitar SENTENCIAS sí desplaza las series de todo lo que venga
#     después en ese mismo fichero. Eso sí rompe los guardados que pasaran por
#     ahí, y la huella tiene que cambiar.
#
# Por eso la huella de un capítulo se calcula sobre las sentencias que ese
# capítulo puede llegar a ejecutar, metiendo en el saco tanto su CONTENIDO
# como su (fichero, serie). Cubre los dos casos de arriba y no se entera de lo
# que pase en ficheros por los que el capítulo no pasa.
# ============================================================================


# En qué capítulo está la partida: "capitulo_en_juego". Se apunta solo, con
# el enganche a config.label_callbacks de más abajo.
# Su "default" vive ahora en variables.rpy, con todos los demas.


init -100 python:

    import hashlib as _hashlib
    import re as _re

    _RE_CAPITULO = _re.compile(r"^capitulo_(\d+)$")

    # La huella de un capítulo no cambia mientras el juego está en marcha, y
    # calcularla recorre el guion entero, así que se guarda la primera vez.
    _firmas_calculadas = {}

    def _texto_de_la_sentencia(nodo):
        """Lo que hay que mirar de una sentencia para saber si ha cambiado.

        Se queda con el contenido que el jugador percibe y con los destinos de
        los saltos. No se mira el número de línea a propósito: mover una
        sentencia de sitio con comentarios no cambia nada de lo que importa.
        """
        import renpy.ast as ast

        if isinstance(nodo, ast.Say):
            # El "who" puede ser una expresión o None, de ahí el str().
            return "say|%s|%s" % (nodo.who, nodo.what)

        if isinstance(nodo, ast.Menu):
            return "menu|" + "|".join(str(it[0]) for it in nodo.items)

        if isinstance(nodo, ast.Jump):
            return "jump|%s|%s" % (nodo.target, nodo.expression)

        if isinstance(nodo, ast.Call):
            return "call|%s|%s" % (nodo.label, nodo.expression)

        if isinstance(nodo, ast.Python):
            return "python|%s" % nodo.code.source

        if isinstance(nodo, ast.Label):
            return "label|%s" % nodo.name

        if isinstance(nodo, ast.Scene):
            return "scene|%s" % (nodo.imspec,)

        if isinstance(nodo, ast.Show):
            return "show|%s" % (nodo.imspec,)

        if isinstance(nodo, ast.Hide):
            return "hide|%s" % (nodo.imspec,)

        # Para lo demás basta con el tipo: lo que identifica la sentencia es
        # su posición en la serie, que se añade aparte.
        return type(nodo).__name__

    def _identidad_de_la_sentencia(nodo):
        """(fichero, serie) tal y como Ren'Py la referencia en los guardados.

        Si esto cambia, el guardado que apuntase a esta sentencia deja de
        poder resolverla. Por eso entra en la huella.
        """
        nombre = getattr(nodo, "name", None)

        if isinstance(nombre, tuple) and len(nombre) >= 3:
            return "%s#%s" % (nombre[0], nombre[2])

        if isinstance(nombre, str):
            return "etiqueta:%s" % nombre

        return "%s#?" % nodo.filename

    def _alcanzables(etiqueta):
        """Todas las sentencias a las que se puede llegar desde una etiqueta.

        Sigue los saltos, las llamadas y las dos ramas de cada menú. Los
        saltos calculados (jump expression) no se pueden seguir, y por eso
        quien llame a esto mete por su cuenta las etiquetas que hagan falta.
        """
        import renpy.ast as ast

        try:
            inicio = renpy.game.script.lookup(etiqueta)
        except Exception:
            return []

        vistos = set()
        encontrados = []
        pendientes = [inicio]

        while pendientes:
            nodo = pendientes.pop()

            if nodo is None or id(nodo) in vistos:
                continue
            vistos.add(id(nodo))
            encontrados.append(nodo)

            if isinstance(nodo, ast.Jump) and not nodo.expression:
                try:
                    pendientes.append(renpy.game.script.lookup(nodo.target))
                except Exception:
                    pass
                continue

            if isinstance(nodo, ast.Call) and not nodo.expression:
                try:
                    pendientes.append(renpy.game.script.lookup(nodo.label))
                except Exception:
                    pass
                # Un "call" vuelve, así que lo de después también se alcanza.
                pendientes.append(nodo.next)
                continue

            if isinstance(nodo, ast.Menu):
                for opcion in nodo.items:
                    pendientes.append(opcion[2][0] if opcion[2] else nodo.next)
                continue

            if isinstance(nodo, ast.Return):
                # De dónde vuelve depende de quién llamó, y eso ya lo cubre la
                # rama del "call" de arriba.
                continue

            pendientes.append(nodo.next)

        return encontrados

    def firma_de_capitulo(numero):
        """Huella de todo lo que el capítulo `numero` puede ejecutar.

        Devuelve None si ese capítulo no existe, que es lo que pasa con un
        guardado de un capítulo que se ha retirado del juego.
        """
        if numero is None:
            return None

        if numero in _firmas_calculadas:
            return _firmas_calculadas[numero]

        etiqueta = "capitulo_%d" % numero

        if not renpy.has_label(etiqueta):
            return None

        # "start" entra siempre: es por donde pasa la partida antes de llegar
        # al capítulo, así que sus sentencias también están referenciadas en el
        # guardado. Su "jump expression" no se puede seguir, de ahí que el
        # capítulo se recorra por separado y se junten los dos conjuntos.
        nodos = {}
        for etq in ("start", etiqueta):
            for nodo in _alcanzables(etq):
                nodos[id(nodo)] = nodo

        piezas = sorted(
            "%s|%s" % (_identidad_de_la_sentencia(n), _texto_de_la_sentencia(n))
            for n in nodos.values()
        )

        digest = _hashlib.sha256(
            "\n".join(piezas).encode("utf-8", "replace")
        ).hexdigest()[:32]

        _firmas_calculadas[numero] = digest
        return digest

    # ------------------------------------------------------------------ #
    # En qué capítulo está la partida
    # ------------------------------------------------------------------ #

    def _apuntar_capitulo(nombre, anormal):
        """Se ejecuta cada vez que el juego entra en una etiqueta.

        Así no hay que acordarse de nada al escribir un capítulo nuevo: basta
        con que se llame capitulo_N, que es lo que ya exige la web.
        """
        if not isinstance(nombre, str):
            return

        encaje = _RE_CAPITULO.match(nombre)
        if encaje:
            store.capitulo_en_juego = int(encaje.group(1))

    config.label_callbacks.append(_apuntar_capitulo)

    # ------------------------------------------------------------------ #
    # Lo que viaja dentro de cada guardado
    # ------------------------------------------------------------------ #

    def _anotar_capitulo(datos):
        """Mete en los metadatos del guardado el capítulo y su huella."""
        numero = getattr(store, "capitulo_en_juego", None)
        datos["_capitulo"] = numero
        datos["_firma_capitulo"] = firma_de_capitulo(numero)

    config.save_json_callbacks.append(_anotar_capitulo)

    # ------------------------------------------------------------------ #
    # La bonificación por tener que rehacer un capítulo
    # ------------------------------------------------------------------ #

    def pedir_bonificacion(numero, firma):
        """Le pide a la web que abone los PA de compensación.

        La web decide si corresponde: sólo los da una vez por capítulo y
        versión, así que llamar aquí de más no regala nada (ver
        bonificacion_rehacer en juego_app/views.py).
        """
        if not renpy.emscripten:
            return

        try:
            import emscripten
            emscripten.run_script(
                "window.pedirBonificacionRehacer(%s, %s)"
                % (("null" if numero is None else str(int(numero))),
                   ("null" if not firma else "'%s'" % firma))
            )
        except Exception as error:
            registrar("No se ha podido pedir la bonificacion: %s" % error)


    def firmas_de_todos_los_capitulos(tope=200):
        """{numero: huella} de cada capítulo que exista en el juego.

        Se buscan por nombre, capitulo_1, capitulo_2..., hasta encontrar un
        hueco grande: no hay forma de listar "los capítulos" porque para Ren'Py
        son etiquetas corrientes. Se tolera algún número suelto que falte por
        si algún día se retira un capítulo del medio.
        """
        firmas = {}
        seguidos_sin_encontrar = 0

        for numero in range(1, tope + 1):
            if renpy.has_label("capitulo_%d" % numero):
                firmas[numero] = firma_de_capitulo(numero)
                seguidos_sin_encontrar = 0
            else:
                seguidos_sin_encontrar += 1
                if seguidos_sin_encontrar >= 5 and firmas:
                    break

        return firmas

    def informar_de_las_firmas():
        """Le pasa a la web la huella actual de cada capítulo.

        Con esto la web puede contestar sola a la pregunta "¿ha cambiado algún
        capítulo desde que este jugador lo terminó?", sin que el jugador tenga
        que volver a entrar en él.

        Se manda al arrancar, una vez. Es barato: son unas pocas cadenas.
        """
        if not renpy.emscripten:
            return

        firmas = firmas_de_todos_los_capitulos()

        if not firmas:
            return

        # Se construye el objeto de JavaScript a mano. Las huellas son
        # hexadecimal y los números enteros, así que no hay nada que escapar,
        # pero se fuerza el formato igualmente para que un valor raro no pueda
        # colarse como código.
        partes = ", ".join(
            '"%d": "%s"' % (int(n), str(f)[:64])
            for n, f in sorted(firmas.items()) if f
        )

        try:
            import emscripten
            emscripten.run_script(
                "window.reportarFirmasDeCapitulos({%s})" % partes)
        except Exception as error:
            registrar("No se han podido informar las firmas: %s" % error)
