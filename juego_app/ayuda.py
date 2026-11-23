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
        'icono': '⚡',
        'preguntas': [
            {
                'pregunta': '¿Qué son los PA?',
                'respuesta':
                    'Son la energía con la que avanzas en la historia. Cada '
                    'paso que das en el juego cuesta 1 PA, así que marcan '
                    'cuánto puedes jugar de una sentada.\n\n'
                    'Los tienes siempre a la vista, en el contador de arriba '
                    'a la derecha.',
            },
            {
                'pregunta': '¿Cómo consigo PA?',
                'respuesta':
                    'Gratis, cada día. Junto al contador de PA aparece un '
                    'regalo: púlsalo y se te ingresan 1000 PA de golpe.\n\n'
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
                    'quedaría la sección y nada más. No hay forma de pagar ni '
                    'de que un paquete sume PA a tu cuenta.\n\n'
                    'Todos los PA de este proyecto se consiguen gratis, '
                    'conectándote cada día.',
            },
        ],
    },
    {
        'clave': 'partida',
        'titulo': 'Jugar y guardar',
        'icono': '🎮',
        'preguntas': [
            {
                'pregunta': '¿Tengo que guardar la partida?',
                'respuesta':
                    'No. Se guarda sola mientras juegas, y va ligada a tu '
                    'cuenta, no al navegador.\n\n'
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
        'icono': '🔁',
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
        'icono': '👤',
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
                    'ti. Si lo dejas vacío, se usa el de la cuenta.',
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
                    'junto a la foto, y se quita con la papelera.',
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
        'icono': '📚',
        'preguntas': [
            {
                'pregunta': '¿Qué guarda la Biblioteca?',
                'respuesta':
                    'Los lugares que visitas, los personajes que conoces y '
                    'los archivos que encuentras. Cada ficha se desbloquea '
                    'sola en cuanto aparece en la historia: algunas al llegar '
                    'al capítulo, y otras justo en el momento en que pasas '
                    'por ese sitio.',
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
                    'aparece abajo, en «Ya utilizados».',
            },
        ],
    },
    {
        'clave': 'problemas',
        'titulo': 'Si algo no va bien',
        'icono': '🔧',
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
