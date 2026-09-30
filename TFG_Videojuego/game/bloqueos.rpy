# ============================================================================
# Sólo el clic izquierdo
#
# El juego vive dentro de la web, y la web es quien manda: ella lleva la
# cuenta de los PA, la de los capítulos terminados y la del fichero de
# guardado. Los controles que trae Ren'Py de fábrica se saltan todo eso:
#
#   - Ctrl (mantenido) y Tab pasan el texto a toda velocidad, así que la
#     historia avanza sin que el cobro de PA de pa.rpy llegue a enterarse.
#   - La rueda del ratón hacia arriba y Re Pág retroceden el diálogo, lo que
#     permite deshacer decisiones ya tomadas (y ya pagadas).
#   - Esc y el clic derecho abren el menú del juego, con sus opciones de
#     guardar, cargar y volver al menú principal, que en este proyecto no
#     debe tocar el jugador: de eso se encarga la web.
#   - Y quedan sueltos otros muchos (s captura la pantalla, f y F11 ponen
#     pantalla completa, h esconde el cuadro de texto, F1 la ayuda, v lee en
#     voz alta...) que se pulsan sin querer y desconciertan.
#
# En vez de ir tachándolos uno a uno, aquí se hace al revés: se da por
# prohibido todo y se salva sólo el clic izquierdo. Es más corto, no se deja
# nada olvidado y, sobre todo, aguanta el futuro: si una versión de Ren'Py
# añade un atajo nuevo, con una lista de prohibidos se colaría, y con esta no.
#
# Esto se hace en Ren'Py y no en el navegador porque el juego corre dentro de
# un canvas: el navegador no ve esas pulsaciones, las recibe ya SDL y las
# reparte según config.keymap.
#
# Dos capas, a propósito:
#   1. Quitar los enlaces (config.keymap y los mandos), para que la acción ni
#      siquiera se dispare.
#   2. Apagar la función entera (config.allow_skipping, rollback_enabled...),
#      para que aunque algo la invoque por otro camino -un botón de una
#      pantalla, por ejemplo- tampoco haga nada.
# ============================================================================


# init 999 y no un init normal: config.keymap lo construye Ren'Py en
# init -1600, y por el camino otros ficheros pueden añadirle cosas. 999 es la
# prioridad más alta que Ren'Py deja usar al juego, así que esta limpieza es
# lo último que pasa y no hay forma de que algo vuelva a meter un enlace
# después.
init 999 python:

    # Lo único que se respeta, en todo el mapa de teclas.
    #
    # Son los dos lados del clic izquierdo: mousedown_1 al apretar y mouseup_1
    # al soltar. Hacen falta los dos. Ren'Py usa el de apretar para saber que
    # el clic empieza encima de un botón (y no tratarlo entonces como un
    # avance de diálogo) y el de soltar para darlo por bueno.
    _permitidos = ("mouseup_1", "mousedown_1")

    def _solo_clic(enlaces):
        """Se queda con los enlaces de clic izquierdo y tira el resto.

        Los nombres pueden llevar modificadores delante separados por guion
        bajo ('noshift_K_s', 'anyrepeat_K_LEFT'), así que se comprueba el
        nombre entero: ninguna variante de mouseup_1 lleva modificador.
        """

        return [e for e in enlaces if e in _permitidos]

    # config.keymap guarda las listas en un tipo propio de Ren'Py, cuyo
    # .remove() no revienta si el elemento no está. Por eso se vacían en el
    # sitio, con [:], en vez de poner una lista nueva encima.
    for _enlaces in config.keymap.values():
        _enlaces[:] = _solo_clic(_enlaces)

    # El mismo diccionario, pero con los valores de fábrica: es el que se
    # consulta si algo restaura la configuración de teclas.
    for _enlaces in config.default_keymap.values():
        _enlaces[:] = _solo_clic(_enlaces)

    # Los mandos no pasan por config.keymap: tienen su propia tabla, que
    # traduce cada botón a nombres de acción. Un mando no es el clic
    # izquierdo, así que se queda vacía entera.
    config.pad_bindings = {}

    # Limpieza. Los nombres que empiezan por guion bajo no viajan en el
    # fichero de guardado, pero tampoco hacen falta una vez hecho esto.
    for _nombre in ("_enlaces", "_permitidos", "_solo_clic"):
        if _nombre in globals():
            del globals()[_nombre]
    del _nombre


# Segunda capa: las funciones apagadas de raíz.
#
# Así, los botones "Atrás" y "Saltar" del menú rápido táctil (screens.rpy) se
# quedan grises en vez de funcionar, y cualquier otra llamada a saltar o a
# retroceder se queda en nada.

# Nada de pasar texto a toda velocidad. Esto es lo que hace que Ctrl no surta
# efecto ni aunque llegue por otra vía.
define config.allow_skipping = False

# El salto rápido de las builds de desarrollo, que ignora incluso el texto
# no leído.
define config.fast_skipping = False

# Nada de retroceder el diálogo. Ojo: esto sólo apaga el retroceso del
# jugador, no el registro interno; guardar y cargar la partida sigue
# funcionando igual, que es de lo que depende la sincronización con la web.
define config.rollback_enabled = False

# En pantallas táctiles, tocar la franja izquierda equivale a retroceder.
# Es el mismo atajo, disfrazado de gesto.
define config.enable_rollback_side = False
