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
                    'Gratis, por conectarte. La primera vez que entras en la '
                    'web cada día se te ingresan 1000 PA de golpe.\n\n'
                    'Sólo cuenta la primera visita del día: recargar la '
                    'página no da más. Y lo que no gastes no se pierde, se '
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
                    'piensas una respuesta. Sólo pagas por avanzar.',
            },
            {
                'pregunta': '¿Qué pasa si me quedo sin PA?',
                'respuesta':
                    'El juego deja de responder y aparece un aviso '
                    'explicándolo. No pierdes nada: tu partida queda guardada '
                    'donde estabas.\n\n'
                    'Vuelve mañana y con la primera conexión recibirás tus PA '
                    'del día.',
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
                    'Sí, desde la sección Capítulos. Pero ojo: al repetirlo, '
                    'la partida guardada que tengas ahora se sustituye por la '
                    'nueva, porque tu cuenta tiene una sola ranura.\n\n'
                    'Lo que no se pierde son los capítulos que ya constan como '
                    'completados: ésos siguen marcados pase lo que pase.',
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
                    'cuando quieras desde Perfil. Es el que aparece en el '
                    'saludo de arriba y el que usa el juego para dirigirse a '
                    'ti. Si lo dejas vacío, se usa el de la cuenta.',
            },
            {
                'pregunta': '¿Para qué sirve poner mi cumpleaños?',
                'respuesta':
                    'Para calcular tu signo del zodiaco, que aparece en tu '
                    'ficha. Elige el día en el calendario y el signo sale '
                    'solo, sin guardar siquiera.\n\n'
                    'No se usa para nada más.',
            },
            {
                'pregunta': '¿Qué pasa con la foto que subo?',
                'respuesta':
                    'Se recorta en cuadrado por el centro y se reduce sola, '
                    'así que no hace falta que la prepares antes. Admite JPG, '
                    'PNG, WEBP y GIF, hasta 5 MB.\n\n'
                    'Se guarda una única foto por cuenta: al subir otra '
                    'sustituye a la anterior. Puedes quitarla cuando quieras.',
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
                    'sola cuando llegas al capítulo en el que aparece.',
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
                'pregunta': 'Repito un capítulo, ¿me dan otra vez sus objetos?',
                'respuesta':
                    'No. Cada objeto se consigue una sola vez, por mucho que '
                    'repitas el capítulo donde aparece. Si no fuera así, se '
                    'podrían acumular copias sin fin.',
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
