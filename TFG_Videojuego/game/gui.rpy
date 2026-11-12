################################################################################
## Inicialización
################################################################################

## La sentencia 'init offset' da preferencia a las sentencias de inicialización
## de este archivo respecto a otros archivos.
init offset = -2

## Llamando 'qui.init' se resetean los estilos a los valores por defecto y se
## establecen la anchura y altura del juego.
init python:
    gui.init(1920, 1080)

## Habilitar comprobaciones de propiedades no válidas o inestables en pantallas
## o transformaciones.
define config.check_conflicting_properties = True


################################################################################
## Variables de configuración de la interfaz.
################################################################################


## Colores #####################################################################
##
## Los colores del texto de la interfaz

## El color enfatizado usado en la interfaz para subrayar texto.
define gui.accent_color = '#0099cc'

## El color del botón de texto cuando no está seleccionado ni enfocado.
define gui.idle_color = '#888888'

## El color 'small' se usa para el texto pequeño, que necesita destacar más.
define gui.idle_small_color = '#aaaaaa'

## El color usado en botones y barras que ganan foco.
define gui.hover_color = '#66c1e0'

## El color del botón de texto seleccionado pero no enfocado. Un botón está
## seleccionado si indica el valor actual de la pantalla o preferencia.
define gui.selected_color = '#ffffff'

## El color de los botones de texto que no pueden ser seleccionados.
define gui.insensitive_color = '#8888887f'

## Colores de la parte vacía de las barras. No se usan directamente, sino en la
## regeneración de las imágenes de barra.
define gui.muted_color = '#003d51'
define gui.hover_muted_color = '#005b7a'

## Colores del texto del diálogo y menú.
define gui.text_color = '#ffffff'
define gui.interface_text_color = '#ffffff'


## Tipos y tamaños de letra ####################################################

## El tipo de letra del texto del juego
define gui.text_font = "DejaVuSans.ttf"

## El tipo de letra de los nombres de personajes
define gui.name_text_font = "DejaVuSans.ttf"

## El tipo de letra del texto externo al juego.
define gui.interface_text_font = "DejaVuSans.ttf"

## El tamaño normal del texto del diálogo.
define gui.text_size = 33

## El tamaño de los nombres de los personajes
define gui.name_text_size = 45

## El color de los nombres. Sin esta línea Ren'Py usa gui.accent_color, un
## azul claro que no se lee sobre el lavanda de la caja del nombre
## (gui/CajaNombrePJ.png). Este es un morado oscuro a juego con su marco.
define gui.name_text_color = '#2b1a6b'

## El tamaño del texto en la interfaz.
define gui.interface_text_size = 33

## El tamaño de etiquetas en la interfaz.
define gui.label_text_size = 36

## El tamaño del texto en las notificaciones.
define gui.notify_text_size = 24

## El tamaño del título del juego.
define gui.title_text_size = 75


## Menú principal y menús del juego ############################################

## Imágenes del menú principal y menús del juego.
define gui.main_menu_background = "gui/main_menu.png"
define gui.game_menu_background = "gui/game_menu.png"


## Diálogo #####################################################################
##
## Estas variables controlan cómo se muestra el diálogo en le pantalla, una
## línea cada vez.

## Altura de la caja de texto que contiene el diálogo.
##
## Ya no la usa la pantalla de diálogo, que se adapta al texto (ver las
## variables de abajo y screen say en screens.rpy). Se deja porque la
## plantilla de Ren'Py la consulta en otros sitios.
define gui.textbox_height = 278

## La caja de diálogo se adapta al texto.
##
## gui/textbox.png (1920x218) se estira en vertical cuando el texto no cabe:
## con 1, 2 o 3 líneas la caja mide lo de siempre, y una frase de 4 líneas la
## hace un poco más alta por arriba. El texto va centrado en vertical dentro.
##
## Altura mínima de la caja: la de la imagen. Bájala si prefieres que las
## frases cortas tengan una caja más baja (con 130, por ejemplo, una frase de
## una línea dejaría la caja bastante más estrecha).
define gui.textbox_minimum_height = 218

## Aire por encima y por debajo del texto, dentro de la caja. Contando los 8
## píxels transparentes del borde de la imagen, quedan unos 28 de margen
## visible, los mismos que tenía el texto antes.
define gui.textbox_ypadding = 36

## Lo que Ren'Py no estira al cambiar el tamaño de la caja: las esquinas
## redondeadas y el marco ondulado de la imagen caben en 40 píxels.
define gui.textbox_borders = Borders(40, 40, 40, 40)

## Cuánto monta la pestaña del nombre sobre la caja. La pestaña mide 79 de
## alto y la imagen de la caja empieza con 7 píxels transparentes, así que
## con 19 quedan unos 12 de pestaña escondidos detrás del borde.
define gui.namebox_overlap = 19

## Colocación vertical de la caja de texto en la pantalla. 0.0 para la parte
## superior, 0.5 para el centro y 1.0 para la parte inferior.
define gui.textbox_yalign = 1.0


## Colocación del nombre del personaje hablante, relativa a la caja de texto.
## Puede ser el númerode píxels desde la esquina superior izquierda, o 0.5 para
## centrar.
##
## Va 42 píxels a la izquierda de donde empieza el diálogo, igual que en el
## diseño original de la plantilla. Si se mueve gui.dialogue_xpos hay que
## mover esto con él, o el nombre queda descolgado del texto.
define gui.name_xpos = 158
define gui.name_ypos = 0

## La alineación horizontal del nombre del personaje. (0.0 es izquierda, 0.5 es
## centro, 1.0 es derecha).
define gui.name_xalign = 0.0

## La caja del nombre es gui/CajaNombrePJ.png (386x144), reducida al 55 %
## para que quede en unos 212x79: con la original, más alta que la letra del
## nombre, la pestaña tapaba media escena. La reducción se hace aquí, sin
## tocar el archivo, para poder ajustarla cambiando un número.
##
## La caja se coloca en el 0 del hueco de 278, y la caja de diálogo dibujada
## empieza en el 67: así la pestaña monta unos 13 píxels sobre su borde, como
## si estuviera apoyada en él, y no llega al texto, que empieza en el 95.
define gui.namebox_image = Transform("gui/CajaNombrePJ.png", zoom=0.55)
define gui.namebox_width = None
define gui.namebox_height = 79

## La pestaña nunca es más estrecha que esto, para que un nombre corto como
## "???" no deje una caja diminuta.
define gui.namebox_minimum_width = 220

## Los bordes de la caja que contiene el nombre del personaje, en orden:
## izquierda, arriba, derecha, abajo.
##
## Los cuatro primeros (12) son el marco ondulado de la imagen ya reducida:
## Ren'Py no lo estira, y así las ondas no se deforman cuando un nombre largo
## ensancha la caja. Los cuatro últimos son relleno extra: 18 más a cada lado,
## para que el nombre no toque el marco, y -4 arriba y abajo, para que la
## letra de 45 quepa en los 79 de alto.
define gui.namebox_borders = Borders(12, 12, 12, 12, 18, -4, 18, -4)

## Si es 'True, el fondo de la caja del nombre será en mosaico, si es 'False',
## el fondo, si la caja del nombre es escalada.
define gui.namebox_tile = False


## Colocación del diálogo relativa a la caja de texto. Puede ser el número de
## píxels relativos a la esquina superor izquierda o 0.5 para centrar.
##
## La caja de texto (gui/textbox.png) ocupa los 1920 píxels de ancho de la
## pantalla, pero el texto venía metido en una columna estrecha en el centro:
## empezaba en el 402 y medía 1116, o sea que sobraban 402 píxels a cada lado.
## Con 200 y 1520 la columna llega hasta el 1720 y quedan márgenes de 200 a
## los dos lados: cabe bastante más texto por línea sin pegarse a los bordes.
##
## Esto no toca el tamaño de la letra: las letras son las mismas, sólo que
## Ren'Py parte el párrafo más tarde, así que hacen falta menos líneas. Y como
## salen menos líneas, sigue sobrando de largo con los 278 píxels de alto de
## la caja.
##
## El ypos se mide desde arriba del hueco de 278, no desde la imagen. La caja
## dibujada (textbox.png, 1920x218) va pegada abajo, así que empieza en el 60
## y su parte visible va del 67 al 269. Con 75 el texto quedaba pegado al
## borde de arriba.
##
## gui.dialogue_ypos YA NO SE USA: desde que la caja se adapta al texto, el
## texto va centrado en vertical dentro de ella, y el aire de arriba y abajo
## lo da gui.textbox_ypadding. gui.dialogue_xpos sí se sigue usando, como
## margen izquierdo del texto dentro de la caja.
define gui.dialogue_xpos = 200
define gui.dialogue_ypos = 105

## La anchura máxima del texto del diálogo, en píxels.
define gui.dialogue_width = 1520

## La alineación horizontal del texto del diálogo. (0.0 es izquierda, 0.5 es
## centro, 1.0 es derecha).
define gui.dialogue_text_xalign = 0.0


## Botones #####################################################################
##
## Estas variables, junto con las imágenes de 'gui/button', controla el aspecto
## de los botones.

## La anchura y altura del botón, en píxels. Si es 'None', Ren'Py calcula el
## tamaño.
define gui.button_width = None
define gui.button_height = None

## Los bordes de cada lado del botón, en orden: izquerda, arriba, derecha,
## abajo.
define gui.button_borders = Borders(6, 6, 6, 6)

## Si es 'True, la imagen de fondo será en mosaico. Si es 'False', la imagen de
## fondo será escalada linealmente.
define gui.button_tile = False

## Tipo de letra del botón.
define gui.button_text_font = gui.interface_text_font

## Tamaño de letra del botón.
define gui.button_text_size = gui.interface_text_size

## El color del texto del botón en varios estados.
define gui.button_text_idle_color = gui.idle_color
define gui.button_text_hover_color = gui.hover_color
define gui.button_text_selected_color = gui.selected_color
define gui.button_text_insensitive_color = gui.insensitive_color

## La alineación horizontal del texto del botón. (0.0 es izquierda, 0.5 es
## centro, 1.0 es derecha).
define gui.button_text_xalign = 0.0


## Estas variables invalidan ajustes para diversos tipos de botones. Ver en la
## documentación los tipos de botones disponibles y el uso de cada uno.
##
## Personalizaciones de la interfaz por defecto:

define gui.radio_button_borders = Borders(27, 6, 6, 6)

define gui.check_button_borders = Borders(27, 6, 6, 6)

define gui.confirm_button_text_xalign = 0.5

define gui.page_button_borders = Borders(15, 6, 15, 6)

define gui.quick_button_borders = Borders(15, 6, 15, 0)
define gui.quick_button_text_size = 21
define gui.quick_button_text_idle_color = gui.idle_small_color
define gui.quick_button_text_selected_color = gui.accent_color

## Se pueden añadir personalizaciones propias con variables con los nombres
## adecuados. Por ejemplo, es posible descomentar la linea siguiente para
## ajustar la anchura de los botones de navegación.

# define gui.navigation_button_width = 250


## Botones de opción ###########################################################
##
## Los botones de opción se utilizan en los menús del juego.

## Al texto de la respuesta no le queda todo el ancho del botón: los bordes
## se descuentan a los dos lados. Con los valores de la plantilla (botón de
## 1185 y bordes de 150) al texto le quedaban 885 píxels, mucho menos que los
## 1520 de la caja de diálogo, y por eso las respuestas largas salían
## apelotonadas en varias líneas.
##
## Ahora el botón mide 1700, así que queda centrado con 110 píxels de margen a
## cada lado en una pantalla de 1920.
define gui.choice_button_width = 1700
define gui.choice_button_height = None
define gui.choice_button_tile = False

## La caja de las respuestas es gui/cajaRespuesta.png, de 1700x88: mide
## justo lo que el botón, así que de ancho no se estira nada. Con el ratón
## encima se usa la misma imagen un 15 % más clara, para que se note cuál se
## va a elegir sin tener que dibujar una segunda versión.
define gui.choice_button_image = "gui/cajaRespuesta.png"
define gui.choice_button_hover_image = Transform("gui/cajaRespuesta.png", matrixcolor=BrightnessMatrix(0.15))

## Ninguna respuesta es más baja que la imagen: así las de una línea la
## muestran tal cual, sin aplastarla. Las de dos líneas crecen un poco.
define gui.choice_button_minimum_height = 88

## Los cuatro primeros números son los del marco: las esquinas redondeadas y
## el borde ondulado de la imagen caben en 20 píxels, que Ren'Py no estira, y
## así no se deforman cuando una respuesta larga hace el botón más alto.
##
## Los cuatro últimos son relleno extra: 70 a los lados, para que el texto
## empiece a los 90 y disponga de 1700 - 90 - 90 = 1520 píxels, los mismos que
## el diálogo; y -8 arriba y abajo, para que una respuesta de dos líneas no
## haga el botón mucho más alto que la imagen.
define gui.choice_button_borders = Borders(20, 20, 20, 20, 70, -8, 70, -8)
define gui.choice_button_text_font = gui.text_font
define gui.choice_button_text_size = gui.text_size
define gui.choice_button_text_xalign = 0.5
## Texto de las respuestas: blanco en reposo para que se lea sobre el azul
## oscuro de cajaRespuesta.png. Con el ratón encima siguen en blanco: el
## brillo cian lo pone el halo de screens.rpy (style choice_button_text).
define gui.choice_button_text_idle_color = '#ffffff'
define gui.choice_button_text_hover_color = '#ffffff'
define gui.choice_button_text_insensitive_color = '#8888887f'


## Botones de partidas #########################################################
##
## El botón de hueco de partida es un botón especial. Contiene una miniatura y
## texto que describe el contenido del hueco de partida. Usa imágenes de 'gui/
## button' como los otros botones.

## Botón de guardar partida
define gui.slot_button_width = 414
define gui.slot_button_height = 309
define gui.slot_button_borders = Borders(15, 15, 15, 15)
define gui.slot_button_text_size = 21
define gui.slot_button_text_xalign = 0.5
define gui.slot_button_text_idle_color = gui.idle_small_color
define gui.slot_button_text_selected_idle_color = gui.selected_color
define gui.slot_button_text_selected_hover_color = gui.hover_color

## La anchura y altura de las miniaturas de las partidas guardadas.
define config.thumbnail_width = 384
define config.thumbnail_height = 216

## Número de columnas y filas de la cuadrícula de partidas guardadas.
define gui.file_slot_cols = 3
define gui.file_slot_rows = 2


## Posicionamiento y espacios ##################################################
##
## Estas variables controlan la posición y espacios de diversos elementos de la
## interfaz.

## Posición del lado izquierdo de los botones de navegación, relativo al lado
## izquierdo de la pantalla.
define gui.navigation_xpos = 60

## Posición vertical del indicador de salto.
define gui.skip_ypos = 15

## Posición vertical de la pantalla de notificación.
define gui.notify_ypos = 68

## Espacio entre opciones de menú.
define gui.choice_spacing = 33

## Botones en la sección de navegación del menú principal y el menú del juego.
define gui.navigation_spacing = 6

## Controla el espacio entre preferencias.
define gui.pref_spacing = 15

## Controla el espacio entre botones de preferencia.
define gui.pref_button_spacing = 0

## Espacio entre botones de página.
define gui.page_spacing = 0

## Espacio entre huecos de guardado.
define gui.slot_spacing = 15

## Posición del texto del menú principal.
define gui.main_menu_text_xalign = 1.0


## Marcos ######################################################################
##
## Estas variables controlan la apariencia de los marcos que pueden contener
## componentes de la interfaz cuando no está presente una ventana.

## Marcos genéricos
define gui.frame_borders = Borders(6, 6, 6, 6)

## Marco usado en la pantalla de confirmación.
define gui.confirm_frame_borders = Borders(60, 60, 60, 60)

## Marco usado en la pantalla de salto.
define gui.skip_frame_borders = Borders(24, 8, 75, 8)

## Marco usado en la pantalla de notificación.
define gui.notify_frame_borders = Borders(24, 8, 60, 8)

## ¿El fondo del marco debe ser en mosaico?
define gui.frame_tile = False


## Barras, barras de desplazamiento y deslizadores #############################
##
## Aquí se controla la apariencia y dimensiones de barras, barras de
## deslizamiento y deslizadores.
##
## La GUI por defecto solo usa deslizadores y barras de deslizamiento
## verticales. Las otras barras solo se usan en pantallas escritas por el
## desarrollador.

## Altura de las barras, barras de deslizamiento y deslizadores horizontales.
## Anchura de barras, barras de deslizamiento y deslizadores verticales.
define gui.bar_size = 38
define gui.scrollbar_size = 18
define gui.slider_size = 38

## 'True' si la imagen de las barras debe ser en mosaico. 'False' si deben ser
## escaladas linealmente.
define gui.bar_tile = False
define gui.scrollbar_tile = False
define gui.slider_tile = False

## Bordes horizontales.
define gui.bar_borders = Borders(6, 6, 6, 6)
define gui.scrollbar_borders = Borders(6, 6, 6, 6)
define gui.slider_borders = Borders(6, 6, 6, 6)

## Bordes verticales.
define gui.vbar_borders = Borders(6, 6, 6, 6)
define gui.vscrollbar_borders = Borders(6, 6, 6, 6)
define gui.vslider_borders = Borders(6, 6, 6, 6)

## Qué hacer con las barras de desplazamiento no desplegables en el menú del
## juego. "hide" las oculta, mientras que None las muestra.
define gui.unscrollable = "hide"


## Historial ###################################################################
##
## La pantalla de historial muestra diálogo que el jugador ya ha visto.

## Número de bloques de historial de diálogo que Ren'Py conserva.
define config.history_length = 250

## Altura de una entrada de la pantalla de historial, o 'None' para altura
## variable a costa de rendimiento.
define gui.history_height = 210

## Espacio adicional para añadir entre las entradas de la pantalla de historial.
define gui.history_spacing = 0

## Posición, anchura y alineación de la etiqueta con el nombre del personaje
## hablante.
define gui.history_name_xpos = 233
define gui.history_name_ypos = 0
define gui.history_name_width = 233
define gui.history_name_xalign = 1.0

## Posición, anchura y alineación del texto del diálogo.
define gui.history_text_xpos = 255
define gui.history_text_ypos = 3
define gui.history_text_width = 1110
define gui.history_text_xalign = 0.0


## Modo-NVL ####################################################################
##
## La pantalla NVL-mode presenta el diálogo hablado por personajes en modo NVL.

## Bordes del fondo de la ventana del modo NVL.
define gui.nvl_borders = Borders(0, 15, 0, 30)

## Máximo número de entradas en modo NVL que Ren'Py presentará. Al presentar más
## entradas, se borrarán las más antiguas.
define gui.nvl_list_length = 6

## Altura de una entrada en modo NVL. Ajusta a 'None' para que las entradas
## ajusten la altura dinámicamente.
define gui.nvl_height = 173

## Espacio entre entradas en modo NVL cuando 'gui.nvl_height' es None, y entre
## las entradas en modo NVL y el menú en modo NVL.
define gui.nvl_spacing = 15

## Posición, anchura y alineación de la etiqueta con el nombre del personaje
## hablante.
define gui.nvl_name_xpos = 645
define gui.nvl_name_ypos = 0
define gui.nvl_name_width = 225
define gui.nvl_name_xalign = 1.0

## Posición, anchura y alineación del texto del diálogo.
define gui.nvl_text_xpos = 675
define gui.nvl_text_ypos = 12
define gui.nvl_text_width = 885
define gui.nvl_text_xalign = 0.0

## Posición, anchura y alineación del texto 'nvl_thought' (texto dicho por el
## personaje 'nvl_narrator').
define gui.nvl_thought_xpos = 360
define gui.nvl_thought_ypos = 0
define gui.nvl_thought_width = 1170
define gui.nvl_thought_xalign = 0.0

## Posición de los botones de menú NVL.
define gui.nvl_button_xpos = 675
define gui.nvl_button_xalign = 0.0


## Localización ################################################################

## Esto controla donde se permite un salto de línea. El valor por defecto es
## adecuado para la mayoria de idiomas. Puede encontrar una lista de valores
## disponibles en https://www.renpy.org/doc/html/style_properties.html#style-
## property-language

define gui.language = "unicode"


################################################################################
## Dispositivos Móviles
################################################################################

init python:

    ## Esto aumenta el tamaño de los bottones rápidos para facilitar su acceso
    ## en tablets y teléfonos.
    @gui.variant
    def touch():

        gui.quick_button_borders = Borders(60, 21, 60, 0)

    ## Esto cambia el tamaño y espaciado de varios elementos de la GUI para
    ## asegurar que sean fácilmente visibles en los teléfonos.
    @gui.variant
    def small():

        ## Tamaños de letra.
        gui.text_size = 45
        gui.name_text_size = 54
        gui.notify_text_size = 38
        gui.interface_text_size = 45
        gui.button_text_size = 45
        gui.label_text_size = 51

        ## Ajusta la colocación de la caja de texto.
        gui.textbox_height = 360
        gui.textbox_minimum_height = 360
        gui.name_xpos = 120
        gui.dialogue_xpos = 135
        gui.dialogue_width = 1650

        ## Cambia el tamaño y espaciado de varios elementos.
        gui.slider_size = 54

        gui.choice_button_width = 1860
        gui.choice_button_text_size = 45

        gui.navigation_spacing = 30
        gui.pref_button_spacing = 15

        gui.history_height = 285
        gui.history_text_width = 1035

        gui.quick_button_text_size = 30

        ## Distribución de botones de archivo.
        gui.file_slot_cols = 2
        gui.file_slot_rows = 2

        ## Modo-NVL
        gui.nvl_height = 255

        gui.nvl_name_width = 458
        gui.nvl_name_xpos = 488

        gui.nvl_text_width = 1373
        gui.nvl_text_xpos = 518
        gui.nvl_text_ypos = 8

        gui.nvl_thought_width = 1860
        gui.nvl_thought_xpos = 30

        gui.nvl_button_width = 1860
        gui.nvl_button_xpos = 30
