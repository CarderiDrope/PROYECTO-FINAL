"""Las preguntas frecuentes de la web.

Va en un módulo de Python y no en un modelo editable desde el panel de
administración, al contrario que las noticias. El motivo es que esto no es
contenido, es documentación: cada respuesta describe cómo se comporta el
código que tiene al lado. Teniéndolas aquí, quien cambie una regla del juego
tiene la explicación en el mismo sitio y la corrige en el mismo commit; en una
tabla de la base de datos se quedaría desfasada en silencio, que es la peor
forma de tener una ayuda.

Para cambiar un texto basta con editar la lista de abajo: son cadenas
normales, sin HTML. Los saltos de párrafo se hacen con líneas en blanco.
"""

SECCIONES = [
    {
        'clave': 'pa',
        'titulo': 'Los PA (Puntos de Acción)',
        'preguntas': [
            {
                'pregunta': '¿Qué son los PA?',
                'respuesta':
                    'Son la energía con la que avanzas en la historia. Cada '
                    'paso que das en el juego cuesta 1 PA, así que marcan '
                    'cuánto puedes jugar de una sentada.\n\n'
                    'Los tienes siempre a la vista en el contador de PA: en '
                    'Inicio, arriba a la derecha; en la pantalla de Jugar, en '
                    'la misma línea que el aviso de guardado; y en las demás '
                    'secciones, justo debajo del menú.',
            },
            {
                'pregunta': '¿Cómo consigo PA?',
                'respuesta':
                    'Gratis, cada día. A la izquierda del contador de PA '
                    'aparece un paquete de regalo: púlsalo y se te ingresan '
                    '1000 PA de golpe.\n\n'
                    'Sólo hay un regalo por día: después de recogerlo '
                    'desaparece hasta el día siguiente. Si no lo pulsas, te '
                    'sigue esperando. Y lo que no gastes no se pierde, se '
                    'suma a lo del día siguiente.',
            },
            {
                'pregunta': '¿Qué me gasta PA exactamente?',
                'respuesta':
                    'Dos cosas, y las dos son decisiones tuyas: pasar de una '
                    'línea de diálogo a la siguiente, y elegir una respuesta '
                    'cuando el juego te pregunta. Cada una cuesta 1 PA.\n\n'
                    'No cuesta nada abrir un capítulo, ni hacer clic en el '
                    'escenario, ni los clics que se te escapen mientras '
                    'piensas una respuesta. Sólo pagas por avanzar.\n\n'
                    'Y releer un capítulo terminado tampoco cuesta: ya lo '
                    'pagaste la primera vez.',
            },
            {
                'pregunta': '¿Qué pasa si me quedo sin PA?',
                'respuesta':
                    'El juego deja de responder y aparece un aviso '
                    'explicándolo. No pierdes nada: tu partida queda guardada '
                    'donde estabas.\n\n'
                    'Vuelve mañana y recoge el regalo de PA del día, junto al '
                    'contador.',
            },
            {
                'pregunta': '¿Por qué me han aparecido 500 PA de golpe?',
                'respuesta':
                    'Es una compensación. Cuando cambiamos un capítulo que tenías '
                    'a medias, tu punto de guardado dentro de ese capítulo deja '
                    'de servir y tienes que empezarlo otra vez. No es culpa tuya, '
                    'así que te abonamos 500 PA por las molestias.\n\n'
                    'Sólo pasa con el capítulo en el que te quedaste: lo que ya '
                    'tengas terminado, tus objetos y tu biblioteca no se tocan.\n\n'
                    'Se paga una sola vez por cada capítulo que te hayamos '
                    'estropeado, así que recargar la página no suma más.',
            },
            {
                'pregunta': '¿Puedo comprar PA?',
                'respuesta':
                    'No. La Tienda existe, pero es una maqueta: enseña cómo '
                    'quedaría la sección y nada más, y lo avisa arriba del '
                    'todo. Los paquetes, con sus frascos y su precio en '
                    'euros en el botón, son de muestra: no hay forma de pagar '
                    'ni de que un paquete sume PA a tu cuenta.\n\n'
                    'Todos los PA de este proyecto se consiguen gratis, '
                    'conectándote cada día.',
            },
        ],
    },
    {
        'clave': 'partida',
        'titulo': 'Jugar y guardar',
        'preguntas': [
            {
                'pregunta': '¿Tengo que guardar la partida?',
                'respuesta':
                    'No. Se guarda sola mientras juegas, y va ligada a tu '
                    'cuenta, no al navegador. Encima del juego verás el aviso '
                    '«Progreso guardado en tu cuenta» con la hora del último '
                    'guardado.\n\n'
                    'Eso quiere decir que puedes cerrar la pestaña, entrar '
                    'desde otro ordenador y seguir exactamente donde lo '
                    'dejaste.',
            },
            {
                'pregunta': '¿Puedo repetir un capítulo que ya terminé?',
                'respuesta':
                    'Sí, y de dos formas distintas. En la sección Capítulos '
                    'verás dos botones en cada capítulo terminado.\n\n'
                    '«Repetir capítulo» lo juega otra vez de forma oficial: la '
                    'partida guardada que tengas ahora se sustituye por la '
                    'nueva, porque tu cuenta tiene una sola ranura, y los '
                    'capítulos siguientes se cierran hasta que lo termines. Lo '
                    'que no se pierde son los capítulos que ya constan como '
                    'completados: ésos siguen marcados pase lo que pase.\n\n'
                    '«Releer capítulo (Sin PAs)» no toca nada de eso. Tienes '
                    'la diferencia en la pregunta de abajo, y toda la '
                    'explicación en la sección «Releer capítulos».',
            },
            {
                'pregunta': '¿Qué diferencia hay entre «Repetir capítulo» y «Releer capítulo»?',
                'respuesta':
                    '«Repetir capítulo» lo juegas otra vez de forma oficial. '
                    'Tu partida guardada actual se sustituye por la nueva, así '
                    'que dejas atrás por donde ibas, y los capítulos '
                    'siguientes se cierran hasta que termines éste. Los que '
                    'ya tenías completados siguen marcados, eso no se pierde '
                    'nunca. Las fichas de la biblioteca que descubriste en '
                    'este capítulo y en los siguientes se vuelven a tapar, y '
                    'reaparecen al pasar otra vez por ellas. Y el inventario '
                    'vuelve a como lo tenías al empezar este capítulo.\n\n'
                    '«Releer capítulo (Sin PAs)» lo vuelves a leer sin tocar '
                    'nada: ni tu partida, ni por dónde vas, ni los objetos, ni '
                    'lo que llevas descubierto, y no cierra ningún capítulo. '
                    'Se guarda aparte, así que puedes dejarlo a medias y '
                    'seguir otro día. Y no gasta PA, porque ya lo pagaste al '
                    'jugarlo.',
            },
            {
                'pregunta': 'Estoy repitiendo un capítulo y los siguientes se han cerrado',
                'respuesta':
                    'Es a propósito. Mientras repites un capítulo de forma '
                    'oficial, los que vienen después se cierran hasta que lo '
                    'termines.\n\n'
                    'El motivo es que tu cuenta guarda una sola partida. Si '
                    'pudieras saltar al siguiente capítulo con la repetición a '
                    'medias, lo que llevaras de ella se perdería sin avisarte. '
                    'Termínala y se abrirán solos.\n\n'
                    'Mientras dure, esos capítulos tampoco se pueden releer: '
                    'su botón desaparece hasta que vuelvan a abrirse. Y si '
                    'tenías una relectura empezada en uno de ellos, no se '
                    'pierde: se queda en pausa y podrás retomarla después.\n\n'
                    'Si lo que querías era echar un vistazo a un capítulo sin '
                    'liarte con todo esto, usa «Releer capítulo (Sin PAs)» en '
                    'uno que siga abierto: ésa no cierra nada.',
            },
            {
                'pregunta': 'Le doy a Jugar y me lleva a la lista de capítulos',
                'respuesta':
                    'Es lo normal cuando no tienes nada a medias. Si '
                    'terminaste el capítulo que tenías entre manos, no hay '
                    'nada que continuar, así que se te lleva a elegir el '
                    'siguiente en vez de dejarte en la última línea de lo que '
                    'ya jugaste.',
            },
        ],
    },
    {
        'clave': 'relectura',
        'titulo': 'Releer capítulos (sin que cuente)',
        'preguntas': [
            {
                'pregunta': '¿Qué es «Releer capítulo (Sin PAs)»?',
                'respuesta':
                    'Una forma de volver a un capítulo que ya terminaste sin '
                    'que nada de lo que hagas afecte a tu partida. Sirve para '
                    'ver una respuesta que no elegiste, releer una escena o '
                    'buscar algo que se te pasó.\n\n'
                    'No es canon: para la historia de tu cuenta, esa lectura '
                    'no ha ocurrido.',
            },
            {
                'pregunta': '¿Qué NO cambia al releer?',
                'respuesta':
                    'Nada de lo tuyo. Ni tu partida guardada, ni por qué '
                    'capítulo vas, ni los capítulos que constan como '
                    'completados, ni los objetos del inventario, ni las '
                    'fichas de la biblioteca.\n\n'
                    'Tampoco cierra ningún capítulo: los demás siguen '
                    'accesibles mientras relees, al contrario que en la '
                    'repetición oficial.\n\n'
                    'Se guarda en un sitio aparte del de tu partida, así que '
                    'no hay forma de que una cosa pise la otra.',
            },
            {
                'pregunta': '¿Gasta PA?',
                'respuesta':
                    'No. Ese capítulo ya lo pagaste al jugarlo por primera '
                    'vez, y no tiene sentido cobrarlo dos veces.\n\n'
                    'De hecho puedes releer aunque te hayas quedado a cero: '
                    'quedarte sin PA no te impide volver a algo que ya está '
                    'pagado.',
            },
            {
                'pregunta': '¿Puedo dejarla a medias y seguir otro día?',
                'respuesta':
                    'Sí. La relectura tiene su propio guardado, así que puedes '
                    'salir cuando quieras y retomarla donde la dejaste.\n\n'
                    'Mientras haya una a medias, la sección Capítulos te lo '
                    'avisa arriba del todo, con un botón para continuarla y '
                    'otro para descartarla.',
            },
            {
                'pregunta': '¿Puedo tener varias relecturas abiertas?',
                'respuesta':
                    'No, sólo una. Si empiezas la de otro capítulo, sustituye '
                    'a la anterior y se pierde por dónde ibas en ella. La web '
                    'te pregunta antes de hacerlo.\n\n'
                    'Es a propósito: son un borrador, y tener varios abiertos '
                    'convertiría en un rompecabezas algo que existe para ser '
                    'cómodo.',
            },
            {
                'pregunta': '¿Cómo sé que estoy releyendo y no jugando de verdad?',
                'respuesta':
                    'Por el título de la pantalla de juego: en vez de «Jugar» '
                    'pone «Relectura - Capítulo X». Justo debajo tienes el '
                    'aviso «Repetición libre», que te recuerda que nada de lo '
                    'que hagas cuenta.\n\n'
                    'Durante una relectura no aparece el aviso de «Progreso '
                    'guardado», porque tu partida no se está tocando.',
            },
            {
                'pregunta': '¿Qué pasa cuando la termino?',
                'respuesta':
                    'Vuelves a la sección de capítulos y su guardado '
                    'desaparece, para que la próxima vez empiece limpia.\n\n'
                    'No se marca ningún capítulo ni se te mueve de sitio: tu '
                    'partida sigue exactamente donde la dejaste.',
            },
        ],
    },
    {
        'clave': 'perfil',
        'titulo': 'Tu perfil',
        'preguntas': [
            {
                'pregunta': '¿Por qué hay dos nombres distintos?',
                'respuesta':
                    'Porque hacen cosas distintas. El de la cuenta es con el '
                    'que inicias sesión y no cambia nunca: es tu llave.\n\n'
                    'El de tu perfil es con el que te ve la web, y lo cambias '
                    'cuando quieras en Perfil, pulsando sobre él. Es el que '
                    'aparece en el '
                    'saludo de arriba y el que usa el juego para dirigirse a '
                    'ti. Si lo dejas vacío, se usa el de la cuenta.\n\n'
                    'Cuando los dos no coinciden, el de la cuenta aparece en '
                    'pequeño justo debajo del de tu perfil, para que no se te '
                    'olvide con cuál entras.',
            },
            {
                'pregunta': '¿Para qué sirve poner mi cumpleaños?',
                'respuesta':
                    'Para calcular tu signo del zodiaco, que aparece en tu '
                    'ficha. En Perfil, pulsa «Pon tu cumpleaños», elige el '
                    'día en el calendario y el signo sale solo a su derecha. '
                    'Se guarda con Intro o con el ✓.\n\n'
                    'No se usa para nada más.',
            },
            {
                'pregunta': '¿Qué pasa con la foto que subo?',
                'respuesta':
                    'Se recorta en cuadrado por el centro y se reduce sola, '
                    'así que no hace falta que la prepares antes. Admite JPG, '
                    'PNG, WEBP y GIF, hasta 5 MB.\n\n'
                    'Se guarda una única foto por cuenta: al subir otra '
                    'sustituye a la anterior. Se cambia con el lápiz que hay '
                    'junto a la foto, y se quita con la papelera. La nueva se '
                    've al momento, sin recargar la página.',
            },
            {
                'pregunta': '¿Cómo añado mis redes sociales?',
                'respuesta':
                    'En Perfil, debajo de tu cumpleaños, pulsa el «+». Elige '
                    'la red (YouTube, Instagram, TikTok, Twitch, X, Discord, '
                    'Bluesky, Tumblr, itch.io u otra) y escribe tu usuario o '
                    'el enlace. El ✓ para guardarla sólo aparece cuando has '
                    'rellenado las dos cosas; si te arrepientes, cancélalo '
                    'con la ×.\n\n'
                    'Puedes tener hasta 5. Para quitar una, pulsa la × que '
                    'tiene al lado.',
            },
            {
                'pregunta': '¿Dónde escribo algo sobre mí?',
                'respuesta':
                    'En el recuadro de la derecha del Perfil, «Biografía '
                    'corta». Pulsa sobre el texto y se abrirá la caja para '
                    'escribir. Admite hasta 300 caracteres y se guarda con '
                    '«Guardar» (o Ctrl+Intro); «Cancelar» o Escape la dejan '
                    'como estaba.',
            },
            {
                'pregunta': '¿Cómo funciona la lista de música?',
                'respuesta':
                    'En Perfil, debajo de la biografía, tienes tu lista. Pulsa '
                    'su nombre para cambiárselo, y el «+» para añadir una '
                    'canción: vale un enlace de YouTube, de SoundCloud o de un '
                    'audio de cualquier web (un .mp3, .ogg, una emisora...). '
                    'El título es opcional: si no lo pones, se coge el de '
                    'YouTube o SoundCloud, o el nombre del archivo. Caben '
                    'hasta 20 canciones; el lápiz cambia el '
                    'título o el enlace de una, y la × la quita.\n\n'
                    'En el reproductor tienes, además de pausa y '
                    'anterior / siguiente: orden aleatorio (las flechas '
                    'cruzadas), repetir (pulsándolo pasa de repetir la lista '
                    'a repetir la canción, con un «1», y a no repetir) y el '
                    'volumen, con el altavoz para silenciar. Se recuerdan en '
                    'tu navegador.\n\n'
                    'Con «Que suene de fondo» encendido, la lista suena por '
                    'toda la web con el reproductor de la barra de arriba, a '
                    'la izquierda, y sigue sin cortarse al cambiar de página. En '
                    'Jugar no suena, porque el juego tiene su propia música. '
                    'Apagado, sólo la oyes en el Perfil, pulsando el ▶ de '
                    'cada canción.\n\n'
                    'Si el navegador no la deja sonar sola al entrar, el botón '
                    'de reproducir se ilumina: púlsalo una vez y listo.\n\n'
                    'Algunas canciones no se pueden oír desde aquí: muchas '
                    'discográficas no dejan que suenen fuera de YouTube, y un '
                    'enlace a una página (no a un audio) no tiene nada que '
                    'tocar. Al añadir una, el Perfil la '
                    'prueba en silencio unos segundos; si no se puede, sale '
                    'marcada en rojo con «no se puede oír desde aquí» y la '
                    'lista se la salta. Prueba con otro vídeo de la misma '
                    'canción, o con el enlace directo al archivo de audio.',
            },
            {
                'pregunta': 'He cambiado mi nombre y el juego sigue con el viejo',
                'respuesta':
                    'El juego lee tu nombre al empezar cada capítulo. Sal del '
                    'juego y vuelve a entrar, y ya te llamará por el nuevo.',
            },
        ],
    },
    {
        'clave': 'coleccion',
        'titulo': 'Biblioteca e inventario',
        'preguntas': [
            {
                'pregunta': '¿Qué guarda la Biblioteca?',
                'respuesta':
                    'Los lugares que visitas, los personajes que conoces y '
                    'los archivos que encuentras. Cada ficha se desbloquea '
                    'sola en cuanto aparece en la historia: algunas al llegar '
                    'al capítulo, y otras justo en el momento en que pasas '
                    'por ese sitio.\n\n'
                    'Los lugares y los personajes tienen cada uno su ficha, '
                    'con su imagen, su descripción y el capítulo en el que '
                    'aparecen.',
            },
            {
                'pregunta': '¿Cómo leo un archivo?',
                'respuesta':
                    'En Biblioteca, entra en «Archivos». Cada sobre de la '
                    'cuadrícula es un documento que has encontrado: púlsalo '
                    'y su contenido aparece en el panel de la derecha.\n\n'
                    'Las casillas grises con una interrogación son los que '
                    'todavía no has descubierto.',
            },
            {
                'pregunta': '¿Por qué no veo lo que me falta por descubrir?',
                'respuesta':
                    'Para no destriparte la historia. Enseñar los títulos de '
                    'lo que todavía no ha salido sería contarte media trama '
                    'por adelantado.\n\n'
                    'Por eso sólo se te dice cuántas fichas te quedan, no '
                    'cuáles.',
            },
            {
                'pregunta': '¿Cómo funciona el inventario?',
                'respuesta':
                    'Tus objetos se ven en una cuadrícula de 5 × 5. Pulsa '
                    'cualquiera y a la derecha verás qué es, si lo tienes o '
                    'ya lo usaste, y en qué capítulo lo conseguiste.\n\n'
                    'Arriba tienes tres pestañas: «En tu mochila» enseña lo '
                    'que llevas encima, «Ya utilizados» lo que ya has gastado '
                    'y «Todos», todo junto. La cuadrícula cambia según la '
                    'pestaña que elijas.',
            },
            {
                'pregunta': 'Repito un capítulo, ¿qué pasa con mis objetos?',
                'respuesta':
                    'Tu inventario vuelve a como lo tenías al empezar ese '
                    'capítulo: lo que conseguiste en él (o en los siguientes) '
                    'desaparece hasta que lo vuelvas a conseguir, y lo que '
                    'gastaste vuelve sin gastar.\n\n'
                    'Nunca se duplica nada: cada objeto lo tienes una sola '
                    'vez, por muchas veces que repitas el capítulo.',
            },
            {
                'pregunta': 'He perdido un objeto que tenía',
                'respuesta':
                    'Recarga la página del inventario. Quien manda sobre lo '
                    'que llevas es tu cuenta, no la partida guardada, así que '
                    'un objeto que se pierda por un fallo vuelve solo.\n\n'
                    'Lo único que no vuelve es lo que ya has gastado: eso '
                    'aparece en la pestaña «Ya utilizados».',
            },
        ],
    },
    {
        'clave': 'aspecto',
        'titulo': 'Modo diurno y nocturno',
        'preguntas': [
            {
                'pregunta': '¿Cómo cambio entre el modo diurno y el nocturno?',
                'respuesta':
                    'Con el botón del sol y la luna de la barra de arriba, '
                    'entre tu saludo y el botón de ayuda. De noche enseña el '
                    'sol (pulsa para pasar a día) y de día, la luna (pulsa '
                    'para volver a noche).\n\n'
                    'El modo nocturno pone los paneles en azul marino con '
                    'letras claras; el diurno, en blanco con un toque lavanda '
                    'y letras oscuras.',
            },
            {
                'pregunta': '¿Qué partes de la web cambian?',
                'respuesta':
                    'Los paneles del Perfil, el Inventario, las secciones de '
                    'la Biblioteca, la Tienda, los Créditos y esta Ayuda. El '
                    'resto de la '
                    'web, y el propio juego, se ven siempre igual.',
            },
            {
                'pregunta': '¿Por qué en otro ordenador me sale el otro modo?',
                'respuesta':
                    'Porque el modo se recuerda en el navegador, no en tu '
                    'cuenta. Cada navegador guarda su elección: cámbialo una '
                    'vez en el nuevo y se quedará así.',
            },
        ],
    },
    {
        'clave': 'problemas',
        'titulo': 'Si algo no va bien',
        'preguntas': [
            {
                'pregunta': 'El juego no carga o se queda en negro',
                'respuesta':
                    'Recarga la página forzando la actualización, con '
                    'Ctrl+F5. Eso obliga al navegador a descargar el juego de '
                    'nuevo en vez de reutilizar lo que tuviera guardado.',
            },
            {
                'pregunta': 'El contador de PA no se mueve mientras juego',
                'respuesta':
                    'Debería bajar con cada línea que pasas. Si se queda '
                    'quieto, recarga con Ctrl+F5.\n\n'
                    'Tu saldo real lo lleva el servidor, así que aunque el '
                    'número de la pantalla se atasque, no vas a perder ni a '
                    'ganar PA por ello.',
            },
            {
                'pregunta': 'Me sale que mi partida es de otra cuenta',
                'respuesta':
                    'Pasa si has entrado con otra cuenta en el mismo '
                    'navegador mientras tenías el juego abierto en otra '
                    'pestaña. Recarga la página y seguirás con la cuenta '
                    'actual.\n\n'
                    'Es una protección: evita que el progreso de una cuenta '
                    'acabe escrito en otra.',
            },
        ],
    },
]


def sesiones_de_ayuda():
    """Devuelve las secciones con el número de preguntas de cada una.

    Lo calcula aquí y no en la plantilla para que la página no tenga que
    contar nada mientras pinta.
    """
    return [
        {**seccion, 'total': len(seccion['preguntas'])}
        for seccion in SECCIONES
    ]


def total_de_preguntas():
    return sum(len(seccion['preguntas']) for seccion in SECCIONES)
