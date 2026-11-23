"""Las preguntas frecuentes de la web.

Va en un módulo de Python y no en un modelo editable desde el panel de
administración. El motivo es que esto no es
contenido, es documentación: cada respuesta describe cómo se comporta el
código que tiene al lado. Teniéndolas aquí, quien cambie una regla del juego
tiene la explicación en el mismo sitio y la corrige en el mismo commit; en una
tabla de la base de datos se quedaría desfasada en silencio, que es la peor
forma de tener una ayuda.

Para cambiar un texto basta con editar la lista de abajo: son cadenas
normales, sin HTML. Los saltos de párrafo se hacen con líneas en blanco.
"""

from django.utils.translation import gettext_lazy

SECCIONES = [
    {
        'clave': 'pa',
        'titulo': gettext_lazy('Los PA (Puntos de Acción)'),
        'preguntas': [
            {
                'pregunta': gettext_lazy('¿Qué son los PA?'),
                'respuesta':
                    gettext_lazy('Son la energía con la que avanzas en la historia. Cada '
                    'paso que das en el juego cuesta 1 PA, así que marcan '
                    'cuánto puedes jugar de una sentada.\n\n'
                    'Los tienes siempre a la vista en el contador de PA: en '
                    'Inicio, arriba a la derecha; en la pantalla de Jugar, en '
                    'la misma línea que el aviso de guardado; y en las demás '
                    'secciones, justo debajo del menú.'),
            },
            {
                'pregunta': gettext_lazy('¿Cómo consigo PA?'),
                'respuesta':
                    gettext_lazy('Gratis, cada día. A la izquierda del contador de PA '
                    'aparece un paquete de regalo: púlsalo y se te ingresan '
                    '1000 PA de golpe.\n\n'
                    'Sólo hay un regalo por día: después de recogerlo '
                    'desaparece hasta el día siguiente. Si no lo pulsas, te '
                    'sigue esperando. Y lo que no gastes no se pierde, se '
                    'suma a lo del día siguiente.'),
            },
            {
                'pregunta': gettext_lazy('¿Qué me gasta PA exactamente?'),
                'respuesta':
                    gettext_lazy('Dos cosas, y las dos son decisiones tuyas: pasar de una '
                    'línea de diálogo a la siguiente, y elegir una respuesta '
                    'cuando el juego te pregunta. Cada una cuesta 1 PA.\n\n'
                    'No cuesta nada abrir un capítulo, ni hacer clic en el '
                    'escenario, ni los clics que se te escapen mientras '
                    'piensas una respuesta. Sólo pagas por avanzar.\n\n'
                    'Y releer un capítulo terminado tampoco cuesta: ya lo '
                    'pagaste la primera vez.'),
            },
            {
                'pregunta': gettext_lazy('¿Qué pasa si me quedo sin PA?'),
                'respuesta':
                    gettext_lazy('El juego deja de responder y aparece un aviso '
                    'explicándolo. No pierdes nada: tu partida queda guardada '
                    'donde estabas.\n\n'
                    'Vuelve mañana y recoge el regalo de PA del día, junto al '
                    'contador.'),
            },
            {
                'pregunta': gettext_lazy('¿Por qué me han aparecido 500 PA de golpe?'),
                'respuesta':
                    gettext_lazy('Es una compensación. Cuando cambiamos un capítulo que tenías '
                    'a medias, tu punto de guardado dentro de ese capítulo deja '
                    'de servir y tienes que empezarlo otra vez. No es culpa tuya, '
                    'así que te abonamos 500 PA por las molestias.\n\n'
                    'Sólo pasa con el capítulo en el que te quedaste: lo que ya '
                    'tengas terminado, tus objetos y tu biblioteca no se tocan.\n\n'
                    'Se paga una sola vez por cada capítulo que te hayamos '
                    'estropeado, así que recargar la página no suma más.'),
            },
            {
                'pregunta': gettext_lazy('¿Puedo comprar PA?'),
                'respuesta':
                    gettext_lazy('No. La Tienda existe, pero es una maqueta: enseña cómo '
                    'quedaría la sección y nada más, y lo avisa arriba del '
                    'todo. Los paquetes, con sus frascos y su precio en '
                    'euros en el botón, son de muestra: no hay forma de pagar '
                    'ni de que un paquete sume PA a tu cuenta.\n\n'
                    'Todos los PA de este proyecto se consiguen gratis, '
                    'conectándote cada día.'),
            },
        ],
    },
    {
        'clave': 'partida',
        'titulo': gettext_lazy('Jugar y guardar'),
        'preguntas': [
            {
                'pregunta': gettext_lazy('¿Tengo que guardar la partida?'),
                'respuesta':
                    gettext_lazy('No. Se guarda sola mientras juegas, y va ligada a tu '
                    'cuenta, no al navegador. Encima del juego verás el aviso '
                    '«Progreso guardado en tu cuenta» con la hora del último '
                    'guardado.\n\n'
                    'Eso quiere decir que puedes cerrar la pestaña, entrar '
                    'desde otro ordenador y seguir exactamente donde lo '
                    'dejaste.'),
            },
            {
                'pregunta': gettext_lazy('¿Puedo repetir un capítulo que ya terminé?'),
                'respuesta':
                    gettext_lazy('Sí, y de dos formas distintas. En la sección Capítulos '
                    'verás dos botones en cada capítulo terminado.\n\n'
                    '«Repetir capítulo» lo juega otra vez de forma oficial: la '
                    'partida guardada que tengas ahora se sustituye por la '
                    'nueva, porque tu cuenta tiene una sola ranura, y los '
                    'capítulos siguientes se cierran hasta que lo termines. Lo '
                    'que no se pierde son los capítulos que ya constan como '
                    'completados: ésos siguen marcados pase lo que pase.\n\n'
                    '«Releer capítulo (Sin PAs)» no toca nada de eso. Tienes '
                    'la diferencia en la pregunta de abajo, y toda la '
                    'explicación en la sección «Releer capítulos».'),
            },
            {
                'pregunta': gettext_lazy('¿Qué diferencia hay entre «Repetir capítulo» y «Releer capítulo»?'),
                'respuesta':
                    gettext_lazy('«Repetir capítulo» lo juegas otra vez de forma oficial. '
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
                    'jugarlo.'),
            },
            {
                'pregunta': gettext_lazy('Estoy repitiendo un capítulo y los siguientes se han cerrado'),
                'respuesta':
                    gettext_lazy('Es a propósito. Mientras repites un capítulo de forma '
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
                    'uno que siga abierto: ésa no cierra nada.'),
            },
            {
                'pregunta': gettext_lazy('Le doy a Jugar y me lleva a la lista de capítulos'),
                'respuesta':
                    gettext_lazy('Es lo normal cuando no tienes nada a medias. Si '
                    'terminaste el capítulo que tenías entre manos, no hay '
                    'nada que continuar, así que se te lleva a elegir el '
                    'siguiente en vez de dejarte en la última línea de lo que '
                    'ya jugaste.'),
            },
        ],
    },
    {
        'clave': 'relectura',
        'titulo': gettext_lazy('Releer capítulos (sin que cuente)'),
        'preguntas': [
            {
                'pregunta': gettext_lazy('¿Qué es «Releer capítulo (Sin PAs)»?'),
                'respuesta':
                    gettext_lazy('Una forma de volver a un capítulo que ya terminaste sin '
                    'que nada de lo que hagas afecte a tu partida. Sirve para '
                    'ver una respuesta que no elegiste, releer una escena o '
                    'buscar algo que se te pasó.\n\n'
                    'No es canon: para la historia de tu cuenta, esa lectura '
                    'no ha ocurrido.'),
            },
            {
                'pregunta': gettext_lazy('¿Qué NO cambia al releer?'),
                'respuesta':
                    gettext_lazy('Nada de lo tuyo. Ni tu partida guardada, ni por qué '
                    'capítulo vas, ni los capítulos que constan como '
                    'completados, ni los objetos del inventario, ni las '
                    'fichas de la biblioteca.\n\n'
                    'Tampoco cierra ningún capítulo: los demás siguen '
                    'accesibles mientras relees, al contrario que en la '
                    'repetición oficial.\n\n'
                    'Se guarda en un sitio aparte del de tu partida, así que '
                    'no hay forma de que una cosa pise la otra.'),
            },
            {
                'pregunta': gettext_lazy('¿Gasta PA?'),
                'respuesta':
                    gettext_lazy('No. Ese capítulo ya lo pagaste al jugarlo por primera '
                    'vez, y no tiene sentido cobrarlo dos veces.\n\n'
                    'De hecho puedes releer aunque te hayas quedado a cero: '
                    'quedarte sin PA no te impide volver a algo que ya está '
                    'pagado.'),
            },
            {
                'pregunta': gettext_lazy('¿Puedo dejarla a medias y seguir otro día?'),
                'respuesta':
                    gettext_lazy('Sí. La relectura tiene su propio guardado, así que puedes '
                    'salir cuando quieras y retomarla donde la dejaste.\n\n'
                    'Mientras haya una a medias, la sección Capítulos te lo '
                    'avisa arriba del todo, con un botón para continuarla y '
                    'otro para descartarla.'),
            },
            {
                'pregunta': gettext_lazy('¿Puedo tener varias relecturas abiertas?'),
                'respuesta':
                    gettext_lazy('No, sólo una. Si empiezas la de otro capítulo, sustituye '
                    'a la anterior y se pierde por dónde ibas en ella. La web '
                    'te pregunta antes de hacerlo.\n\n'
                    'Es a propósito: son un borrador, y tener varios abiertos '
                    'convertiría en un rompecabezas algo que existe para ser '
                    'cómodo.'),
            },
            {
                'pregunta': gettext_lazy('¿Cómo sé que estoy releyendo y no jugando de verdad?'),
                'respuesta':
                    gettext_lazy('Por el título de la pantalla de juego: en vez de «Jugar» '
                    'pone «Relectura - Capítulo X». Justo debajo tienes el '
                    'aviso «Repetición libre», que te recuerda que nada de lo '
                    'que hagas cuenta.\n\n'
                    'Durante una relectura no aparece el aviso de «Progreso '
                    'guardado», porque tu partida no se está tocando.'),
            },
            {
                'pregunta': gettext_lazy('¿Qué pasa cuando la termino?'),
                'respuesta':
                    gettext_lazy('Vuelves a la sección de capítulos y su guardado '
                    'desaparece, para que la próxima vez empiece limpia.\n\n'
                    'No se marca ningún capítulo ni se te mueve de sitio: tu '
                    'partida sigue exactamente donde la dejaste.'),
            },
        ],
    },
    {
        'clave': 'perfil',
        'titulo': gettext_lazy('Tu perfil'),
        'preguntas': [
            {
                'pregunta': gettext_lazy('¿Por qué hay dos nombres distintos?'),
                'respuesta':
                    gettext_lazy('Porque hacen cosas distintas. El de la cuenta es con el '
                    'que inicias sesión y no cambia nunca: es tu llave.\n\n'
                    'El de tu perfil es con el que te ve la web, y lo cambias '
                    'cuando quieras en Perfil, pulsando sobre él. Es el que '
                    'aparece en el '
                    'saludo de arriba y el que usa el juego para dirigirse a '
                    'ti. Si lo dejas vacío, se usa el de la cuenta.\n\n'
                    'Cuando los dos no coinciden, el de la cuenta aparece en '
                    'pequeño justo debajo del de tu perfil, para que no se te '
                    'olvide con cuál entras.'),
            },
            {
                'pregunta': gettext_lazy('¿Para qué sirve poner mi cumpleaños?'),
                'respuesta':
                    gettext_lazy('Para calcular tu signo del zodiaco, que aparece en tu '
                    'ficha. En Perfil, pulsa «Pon tu cumpleaños», elige el '
                    'día en el calendario y el signo sale solo a su derecha. '
                    'Se guarda con Intro o con el ✓.\n\n'
                    'No se usa para nada más.'),
            },
            {
                'pregunta': gettext_lazy('¿Qué pasa con la foto que subo?'),
                'respuesta':
                    gettext_lazy('Se recorta en cuadrado por el centro y se reduce sola, '
                    'así que no hace falta que la prepares antes. Admite JPG, '
                    'PNG, WEBP y GIF, hasta 5 MB.\n\n'
                    'Se guarda una única foto por cuenta: al subir otra '
                    'sustituye a la anterior. Se cambia con el lápiz que hay '
                    'junto a la foto, y se quita con la papelera. La nueva se '
                    've al momento, sin recargar la página.'),
            },
            {
                'pregunta': gettext_lazy('¿Cómo añado mis redes sociales?'),
                'respuesta':
                    gettext_lazy('En Perfil, debajo de tu cumpleaños, pulsa el «+». Elige '
                    'la red (YouTube, Instagram, TikTok, Twitch, X, Discord, '
                    'Bluesky, Tumblr, itch.io u otra) y escribe tu usuario o '
                    'el enlace. El ✓ para guardarla sólo aparece cuando has '
                    'rellenado las dos cosas; si te arrepientes, cancélalo '
                    'con la ×.\n\n'
                    'Puedes tener hasta 5. Para quitar una, pulsa la × que '
                    'tiene al lado.'),
            },
            {
                'pregunta': gettext_lazy('¿Dónde escribo algo sobre mí?'),
                'respuesta':
                    gettext_lazy('En el recuadro de la derecha del Perfil, «Biografía '
                    'corta». Pulsa sobre el texto y se abrirá la caja para '
                    'escribir. Admite hasta 300 caracteres y se guarda con '
                    '«Guardar» (o Ctrl+Intro); «Cancelar» o Escape la dejan '
                    'como estaba.'),
            },
            {
                'pregunta': gettext_lazy('¿Y la lista de música?'),
                'respuesta':
                    gettext_lazy('Está en el Perfil, debajo de la biografía. Tiene su '
                    'propia sección en esta ayuda: «Lista de música».'),
            },
            {
                'pregunta': gettext_lazy('¿Cómo cambio mi contraseña o elimino mi cuenta?'),
                'respuesta':
                    gettext_lazy('En el Perfil, debajo de las redes sociales, en el '
                    'apartado «Cuenta». Para cambiar la contraseña tendrás '
                    'que escribir la actual y dos veces la nueva; tu sesión '
                    'sigue abierta.\n\n'
                    'Eliminar la cuenta borra todo lo tuyo (perfil, partida, '
                    'PA, inventario, Biblioteca y lista de música) y no se '
                    'puede deshacer, así que te pedirá tu contraseña para '
                    'confirmarlo.'),
            },
            {
                'pregunta': gettext_lazy('He cambiado mi nombre y el juego sigue con el viejo'),
                'respuesta':
                    gettext_lazy('El juego lee tu nombre al empezar cada capítulo. Sal del '
                    'juego y vuelve a entrar, y ya te llamará por el nuevo.'),
            },
        ],
    },
    {
        'clave': 'coleccion',
        'titulo': gettext_lazy('Biblioteca e inventario'),
        'preguntas': [
            {
                'pregunta': gettext_lazy('¿Qué guarda la Biblioteca?'),
                'respuesta':
                    gettext_lazy('Los lugares que visitas, los personajes que conoces y '
                    'los archivos que encuentras. Cada ficha se desbloquea '
                    'sola en cuanto aparece en la historia: algunas al llegar '
                    'al capítulo, y otras justo en el momento en que pasas '
                    'por ese sitio.\n\n'
                    'Los lugares y los personajes tienen cada uno su ficha, '
                    'con su imagen, su descripción y el capítulo en el que '
                    'aparecen.'),
            },
            {
                'pregunta': gettext_lazy('¿Cómo leo un archivo?'),
                'respuesta':
                    gettext_lazy('En Biblioteca, entra en «Archivos». Cada sobre de la '
                    'cuadrícula es un documento que has encontrado: púlsalo '
                    'y su contenido aparece en el panel de la derecha.\n\n'
                    'Las casillas grises con una interrogación son los que '
                    'todavía no has descubierto.'),
            },
            {
                'pregunta': gettext_lazy('¿Qué es el Love-o-metro?'),
                'respuesta':
                    gettext_lazy('Es la pastilla rosa con un porcentaje que sale en la '
                    'ficha de cada personaje, en Biblioteca > Personajes, a '
                    'la derecha del capítulo en el que lo conociste: lo que '
                    'ese personaje te aprecia según lo que vas decidiendo en '
                    'el juego. Algunas respuestas le gustan y otras no, y '
                    'cada una mueve la barra un 10 %.\n\n'
                    'Puede quedar por debajo de cero: entonces la barra se '
                    'queda vacía y el porcentaje sale en negativo. No a todo '
                    'el mundo se le cae bien a la primera.\n\n'
                    'Si repites un capítulo, lo que decidiste en él deja de '
                    'contar hasta que vuelvas a decidirlo. Lo que elijas en '
                    'una relectura no cuenta nunca.'),
            },
            {
                'pregunta': gettext_lazy('¿Cómo sé qué respuestas le gustan a cada personaje?'),
                'respuesta':
                    gettext_lazy('El juego no te lo dice: igual que en la vida real, '
                    'tendrás que ir conociéndolos. Después de un capítulo, '
                    'pásate por Biblioteca > Personajes y mira cómo ha '
                    'cambiado su Love-o-metro.'),
            },
            {
                'pregunta': gettext_lazy('¿Por qué no veo lo que me falta por descubrir?'),
                'respuesta':
                    gettext_lazy('Para no destriparte la historia. Enseñar los títulos de '
                    'lo que todavía no ha salido sería contarte media trama '
                    'por adelantado.\n\n'
                    'Por eso sólo se te dice cuántas fichas te quedan, no '
                    'cuáles.'),
            },
            {
                'pregunta': gettext_lazy('¿Cómo funciona el inventario?'),
                'respuesta':
                    gettext_lazy('Tus objetos se ven en una cuadrícula de 5 × 5. Pulsa '
                    'cualquiera y a la derecha verás qué es, si lo tienes o '
                    'ya lo usaste, y en qué capítulo lo conseguiste.\n\n'
                    'Arriba tienes tres pestañas: «En tu mochila» enseña lo '
                    'que llevas encima, «Ya utilizados» lo que ya has gastado '
                    'y «Todos», todo junto. La cuadrícula cambia según la '
                    'pestaña que elijas.'),
            },
            {
                'pregunta': gettext_lazy('Repito un capítulo, ¿qué pasa con mis objetos?'),
                'respuesta':
                    gettext_lazy('Tu inventario vuelve a como lo tenías al empezar ese '
                    'capítulo: lo que conseguiste en él (o en los siguientes) '
                    'desaparece hasta que lo vuelvas a conseguir, y lo que '
                    'gastaste vuelve sin gastar.\n\n'
                    'Nunca se duplica nada: cada objeto lo tienes una sola '
                    'vez, por muchas veces que repitas el capítulo.'),
            },
            {
                'pregunta': gettext_lazy('He perdido un objeto que tenía'),
                'respuesta':
                    gettext_lazy('Recarga la página del inventario. Quien manda sobre lo '
                    'que llevas es tu cuenta, no la partida guardada, así que '
                    'un objeto que se pierda por un fallo vuelve solo.\n\n'
                    'Lo único que no vuelve es lo que ya has gastado: eso '
                    'aparece en la pestaña «Ya utilizados».'),
            },
        ],
    },
    {
        'clave': 'musica',
        'titulo': gettext_lazy('Lista de música'),
        'preguntas': [
            {
                'pregunta': gettext_lazy('¿Qué es la lista de música?'),
                'respuesta':
                    gettext_lazy('Una lista de canciones tuyas que puede sonar de fondo '
                    'mientras navegas por la web. La montas en el Perfil, '
                    'debajo de la biografía, y se escucha con el reproductor '
                    'de la barra de arriba, a la izquierda.\n\n'
                    'Pulsa su nombre (en negrita) para cambiárselo. Si lo '
                    'dejas vacío, se llama «Mi lista de música».'),
            },
            {
                'pregunta': gettext_lazy('¿Cómo añado una canción?'),
                'respuesta':
                    gettext_lazy('Pulsa el «+» de la lista, escribe el título si quieres y '
                    'pega el enlace. Valen tres tipos:\n\n'
                    '- SoundCloud (soundcloud.com/...): es lo más '
                    'recomendable, casi siempre se pueden oír.\n'
                    '- Un audio de cualquier web: el enlace directo al '
                    'archivo (.mp3, .ogg, .wav, .m4a...) o a una emisora de '
                    'radio online.\n'
                    '- YouTube: se pueden poner, pero muchas no suenan (mira '
                    'la pregunta de las canciones en rojo).\n\n'
                    'El título es opcional: si no lo pones, se coge el de '
                    'SoundCloud o YouTube, o el nombre del archivo. Caben '
                    'hasta 20 canciones.'),
            },
            {
                'pregunta': gettext_lazy('¿Puedo poner canciones de Spotify o de otras webs?'),
                'respuesta':
                    gettext_lazy('No. Spotify, Apple Music, Bandcamp y similares sólo dejan '
                    'escuchar su música dentro de su propia web o aplicación: '
                    'no hay forma de que suene desde aquí.\n\n'
                    'Si pegas un enlace así (o el de una página cualquiera, '
                    'que no es un audio), la web lo acepta, pero al probarlo '
                    'lo marcará en rojo.'),
            },
            {
                'pregunta': gettext_lazy('¿Cómo cambio o quito una canción?'),
                'respuesta':
                    gettext_lazy('Cada canción tiene tres botones a la derecha: el de la '
                    'flecha abre su enlace original, el lápiz deja cambiar el '
                    'título o el enlace (se guarda con el ✓ o Intro, y la × o '
                    'Escape lo dejan como estaba) y la × la quita de la '
                    'lista.\n\n'
                    'Si cambias el enlace, la canción se vuelve a comprobar.'),
            },
            {
                'pregunta': gettext_lazy('Una canción sale en rojo, «no se puede oír desde aquí»'),
                'respuesta':
                    gettext_lazy('Al añadir una canción, el Perfil la prueba en silencio '
                    'unos segundos (mientras, pone «comprobando…»). Si no '
                    'puede sonar desde esta web, se queda marcada en rojo y '
                    'el reproductor se la salta.\n\n'
                    'Pasa sobre todo con YouTube: muchas discográficas no '
                    'dejan que sus vídeos suenen fuera de youtube.com. '
                    'También con enlaces que no son un audio, o con vídeos y '
                    'canciones que se han borrado.\n\n'
                    'Prueba con la misma canción en SoundCloud, con otro '
                    'vídeo (un videoclip o una versión con letra) o con el '
                    'enlace directo al archivo de audio. Edítala con el lápiz '
                    'y se volverá a comprobar.'),
            },
            {
                'pregunta': gettext_lazy('¿Dónde suena la música?'),
                'respuesta':
                    gettext_lazy('Depende del interruptor «Que suene de fondo», al lado del '
                    'nombre de la lista:\n\n'
                    '- Encendido: suena por toda la web, y no se corta al '
                    'cambiar de página.\n'
                    '- Apagado: sólo en el Perfil, cuando pulsas el ▶ de una '
                    'canción. Al salir del Perfil, se para.\n\n'
                    'En Jugar nunca suena, porque el juego tiene su propia '
                    'música. Al salir del juego, la canción que sonaba vuelve '
                    'a empezar desde el principio (o sigue en pausa, si la '
                    'tenías pausada).'),
            },
            {
                'pregunta': gettext_lazy('¿Qué hace cada botón del reproductor?'),
                'respuesta':
                    gettext_lazy('De izquierda a derecha, después del nombre de la lista y '
                    'de la canción:\n\n'
                    '- Flechas cruzadas: orden aleatorio. En rosa, puesto. '
                    'Suenan todas antes de repetir ninguna.\n'
                    '- Anterior: si la canción lleva más de 3 segundos, vuelve '
                    'a su principio; si no, va a la que sonó antes.\n'
                    '- Reproducir / pausa.\n'
                    '- Siguiente.\n'
                    '- Repetir: cada vez que lo pulsas cambia entre repetir la '
                    'lista (al acabar la última, vuelve a la primera), '
                    'repetir la canción (sale un «1») y no repetir (apagado: '
                    'al acabar la lista, se para).\n'
                    '- Altavoz y barra: el volumen. El altavoz silencia y '
                    'quita el silencio.\n\n'
                    'El aleatorio, el repetir y el volumen se recuerdan en '
                    'tu navegador, también para otro día.'),
            },
            {
                'pregunta': gettext_lazy('Tengo la música de fondo encendida y no suena'),
                'respuesta':
                    gettext_lazy('Muchos navegadores no dejan que una web empiece a sonar '
                    'sola sin que hayas pulsado nada. Si pasa, el botón de '
                    'reproducir del reproductor se ilumina con un halo rosa: '
                    'púlsalo una vez y ya seguirá sonando.\n\n'
                    'Si tampoco así, mira que el volumen no esté a cero o en '
                    'silencio, y que la canción no esté marcada en rojo en '
                    'el Perfil.'),
            },
            {
                'pregunta': gettext_lazy('¿Otra persona puede ver u oír mi lista?'),
                'respuesta':
                    gettext_lazy('No. La lista es tuya y sólo suena en tu sesión: nadie '
                    'más la ve ni la oye, y sólo tú puedes cambiarla.'),
            },
        ],
    },
    {
        'clave': 'aspecto',
        'titulo': gettext_lazy('Modo diurno y nocturno'),
        'preguntas': [
            {
                'pregunta': gettext_lazy('¿Cómo cambio entre el modo diurno y el nocturno?'),
                'respuesta':
                    gettext_lazy('Con el botón del sol y la luna de la barra de arriba, '
                    'entre tu saludo y el botón de ayuda. De noche enseña el '
                    'sol (pulsa para pasar a día) y de día, la luna (pulsa '
                    'para volver a noche).\n\n'
                    'El modo nocturno pone los paneles en azul marino con '
                    'letras claras; el diurno, en blanco con un toque lavanda '
                    'y letras oscuras.'),
            },
            {
                'pregunta': gettext_lazy('¿Qué partes de la web cambian?'),
                'respuesta':
                    gettext_lazy('Los paneles del Perfil, el Inventario, las secciones de '
                    'la Biblioteca, la Tienda, los Créditos y esta Ayuda, y '
                    'el contador de PA (blanco de día, azul de noche). La '
                    'barra de arriba con el reproductor de música, el resto '
                    'de la web y el propio juego se ven siempre igual.'),
            },
            {
                'pregunta': gettext_lazy('¿Por qué en otro ordenador me sale el otro modo?'),
                'respuesta':
                    gettext_lazy('Porque el modo se recuerda en el navegador, no en tu '
                    'cuenta. Cada navegador guarda su elección: cámbialo una '
                    'vez en el nuevo y se quedará así.'),
            },
        ],
    },
    {
        'clave': 'idioma',
        'titulo': gettext_lazy('Idioma'),
        'preguntas': [
            {
                'pregunta': gettext_lazy('¿Cómo cambio el idioma?'),
                'respuesta':
                    gettext_lazy('Con la bandera de la barra de arriba, entre el botón '
                    'del sol y la luna y el de ayuda (en el inicio de sesión '
                    'y el registro, arriba a la derecha). Enseña la bandera '
                    'del idioma en el que estás; púlsala y se despliegan los '
                    'demás.\n\n'
                    'Hay ocho: español, inglés, francés, portugués, alemán, '
                    'italiano, japonés y élfico (el sindarin de Tolkien). Cada '
                    'uno sale con su nombre en su propio idioma. Al elegir '
                    'uno, la web se recarga ya en ese idioma, y el juego '
                    'también se pone en él.'),
            },
            {
                'pregunta': gettext_lazy('¿Por qué el élfico sale con unas letras que no entiendo?'),
                'respuesta':
                    gettext_lazy('Porque está escrito en tengwar, el alfabeto que '
                    'Tolkien inventó para sus elfos: el mismo de la '
                    'inscripción de la Puerta de Moria. Es un guiño, así que '
                    'no hace falta entenderlo.\n\n'
                    'Los números, tu nombre, los PA y los nombres de marcas '
                    'se quedan en letras normales. Si te pierdes, la bandera '
                    'sigue en el mismo sitio: púlsala y vuelve a tu idioma.'),
            },
            {
                'pregunta': gettext_lazy('¿Se cambia también el juego?'),
                'respuesta':
                    gettext_lazy('Sí: la historia, los menús y las respuestas del juego '
                    'salen en el idioma que tengas elegido en la web. Si lo '
                    'cambias con un capítulo a medias, sal del juego y '
                    'vuelve a entrar para verlo en el idioma nuevo.\n\n'
                    'Los nombres propios (La Botica, Celnaria, Glen, '
                    'Oliver...) se quedan igual en todos los idiomas.'),
            },
            {
                'pregunta': gettext_lazy('¿Por qué el élfico no está traducido del todo bien?'),
                'respuesta':
                    gettext_lazy('El sindarin es una lengua que inventó Tolkien, y tiene '
                    'el vocabulario que él dejó escrito: no existen palabras '
                    'para muchas cosas de hoy (contraseña, navegador, '
                    'enlace...). La traducción al élfico es una adaptación, '
                    'con palabras que lo imitan cuando no hay otras, así que '
                    'tómatela como un guiño más que como una traducción '
                    'exacta.'),
            },
            {
                'pregunta': gettext_lazy('¿El idioma se guarda en mi cuenta?'),
                'respuesta':
                    gettext_lazy('No, en el navegador, como el modo diurno y nocturno. '
                    'Así sirve también antes de iniciar sesión. En otro '
                    'ordenador tendrás que elegirlo una vez.'),
            },
        ],
    },
    {
        'clave': 'problemas',
        'titulo': gettext_lazy('Si algo no va bien'),
        'preguntas': [
            {
                'pregunta': gettext_lazy('El juego no carga o se queda en negro'),
                'respuesta':
                    gettext_lazy('Recarga la página forzando la actualización, con '
                    'Ctrl+F5. Eso obliga al navegador a descargar el juego de '
                    'nuevo en vez de reutilizar lo que tuviera guardado.'),
            },
            {
                'pregunta': gettext_lazy('Veo cuadraditos en vez de letras'),
                'respuesta':
                    gettext_lazy('Pasa en élfico o en japonés cuando el navegador todavía '
                    'no tiene la fuente con esas letras. Recarga la página '
                    'con Ctrl+F5 para que la descargue de nuevo.'),
            },
            {
                'pregunta': gettext_lazy('El contador de PA no se mueve mientras juego'),
                'respuesta':
                    gettext_lazy('Debería bajar con cada línea que pasas. Si se queda '
                    'quieto, recarga con Ctrl+F5.\n\n'
                    'Tu saldo real lo lleva el servidor, así que aunque el '
                    'número de la pantalla se atasque, no vas a perder ni a '
                    'ganar PA por ello.'),
            },
            {
                'pregunta': gettext_lazy('Me sale que mi partida es de otra cuenta'),
                'respuesta':
                    gettext_lazy('Pasa si has entrado con otra cuenta en el mismo '
                    'navegador mientras tenías el juego abierto en otra '
                    'pestaña. Recarga la página y seguirás con la cuenta '
                    'actual.\n\n'
                    'Es una protección: evita que el progreso de una cuenta '
                    'acabe escrito en otra.'),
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
