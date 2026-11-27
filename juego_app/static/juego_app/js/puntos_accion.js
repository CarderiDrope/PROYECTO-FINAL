/* =========================================================================
 * puntos_accion.js
 *
 * Cobra 1 PA (Punto de Acción) por cada paso que da el jugador en la
 * historia, y corta el avance cuando el saldo llega a cero.
 *
 * Va dentro del iframe del juego, junto a sync_partida.js, porque es ahí
 * donde ocurren los clics: la build web de Ren'Py es un <canvas> al que SDL
 * le engancha los eventos del ratón y del teclado.
 *
 * Quién decide cuándo se cobra
 * ----------------------------
 * Ren'Py, no este guion. El juego llama a window.pa_cobrar() cada vez que
 * muestra una línea de diálogo nueva (ver TFG_Videojuego/game/pa.rpy), y aquí
 * sólo se lleva la cuenta.
 *
 * Antes se cobraba aquí, contando los clics que caían sobre el juego, y estaba
 * mal: desde el navegador no hay forma de saber si un clic ha hecho avanzar
 * algo. Con una pregunta en pantalla, clicar fuera de los botones o mirar el
 * escenario descontaba PA sin que pasara nada en la historia.
 *
 * Lo que sí se sigue haciendo aquí
 * --------------------------------
 * Bloquear la entrada cuando el saldo llega a cero. Se escucha en window en
 * fase de CAPTURA, la que va de fuera hacia dentro, así que este guion ve el
 * evento antes que el canvas y puede pararlo en seco con
 * stopImmediatePropagation: SDL nunca se entera y Ren'Py no avanza.
 *
 * Los gastos no se mandan de uno en uno: se acumulan unas décimas y se suben
 * juntos, porque una partida son cientos de líneas y serían cientos de
 * peticiones. El saldo bueno es siempre el que responde el servidor.
 * ========================================================================= */

(function () {
    'use strict';

    // Sube con VERSION_ESTATICOS de settings.py. Se escribe en la consola al
    // arrancar, para poder comprobar que el navegador está ejecutando la
    // versión de ahora y no una copia vieja de su caché.
    var VERSION = '12';

    /*
     * ¿Es una relectura? Entonces esto no cobra nada.
     *
     * El jugador ya pagó ese capítulo la primera vez, y la repetición libre
     * existe para volver a mirar algo que se dejó, no para volver a comprarlo.
     *
     * Se lee de la URL del iframe, igual que lo hace el guion de guardado. Y
     * el servidor lo comprueba por su cuenta: aquí sólo se evita mandar el
     * cobro, allí se evita aceptarlo.
     */
    var ES_RELECTURA = (function () {
        try {
            return new URLSearchParams(window.location.search)
                .get('modo') === 'libre';
        } catch (error) {
            return false;
        }
    })();

    var personalizada = window.CONFIG_PA || {};

    var CONFIG = {
        urlEstado: personalizada.urlEstado || '/api/pa/estado/',
        urlGastar: personalizada.urlGastar || '/api/pa/gastar/',

        // Espera antes de reintentar una subida que ha fallado. Sólo se usa
        // cuando algo va mal: en marcha normal cada PA se manda en el acto.
        msReintento: 1500,

        // Teclas con las que Ren'Py también pasa de línea. El ratón no es la
        // única forma de avanzar, y si no se cobrasen se podría jugar entero
        // a base de espacio.
        teclasQueAvanzan: [' ', 'Enter', 'ArrowDown', 'ArrowRight', 'PageDown']
    };

    // ---------------------------------------------------------------------
    // Estado
    // ---------------------------------------------------------------------

    var saldo = null;        // null = todavía no se sabe; se pide al arrancar.
    var idUsuario = null;    // Lo dice el servidor al consultar el saldo.
    var pendientes = 0;      // Gastados aún no comunicados al servidor.
    var temporizador = null; // Sólo para reintentar tras un fallo.
    var subiendo = false;    // Hay una petición en vuelo ahora mismo.
    var avisoDado = false;

    // Contadores de diagnóstico. Ya no se pintan en ninguna parte: el jugador
    // ve los PA en la cabecera de la web y sólo ahí. Se conservan porque salen
    // en la consola del navegador cuando algo falla, que es donde hacen falta
    // si hubiera que volver a investigar.
    var fallos = 0;      // Subidas al servidor seguidas que han fallado.
    var cobrados = 0;    // PA que ha pedido cobrar el juego (Ren'Py).
    var enviados = 0;    // PA que el servidor ha confirmado.

    function log() {
        if (!window.console || !console.log) {
            return;
        }
        // Con la hora delante: al pegar el registro en una conversación se ve
        // si las cosas pasan una por clic o todas de golpe al final.
        var ahora = new Date();
        var sello = ('0' + ahora.getMinutes()).slice(-2) + ':' +
                    ('0' + ahora.getSeconds()).slice(-2) + '.' +
                    ('00' + ahora.getMilliseconds()).slice(-3);
        console.log.apply(console, ['[PA ' + sello + ']']
            .concat([].slice.call(arguments)));
    }

    function obtenerCookie(nombre) {
        var trozos = (document.cookie || '').split(';');
        for (var i = 0; i < trozos.length; i++) {
            var trozo = trozos[i].trim();
            if (trozo.indexOf(nombre + '=') === 0) {
                return decodeURIComponent(trozo.slice(nombre.length + 1));
            }
        }
        return null;
    }

    function usuarioId() {
        // Lo dice el servidor al consultar el saldo, y no la build: así, si
        // se entra con otra cuenta en el mismo navegador, lo que manda es la
        // sesión y no un número escrito en un fichero estático.
        return idUsuario;
    }

    /* Actualiza el contador de PA de la cabecera de la web.
     *
     * Lo hace de dos formas, y el orden importa:
     *
     *   1. Llamando a window.parent.actualizarPA(). Es una llamada normal y
     *      corriente, permitida porque el iframe y la página son del mismo
     *      origen, y repinta la cifra DENTRO de esta misma llamada. Ésta es la
     *      que hace que el número baje con cada clic.
     *
     *   2. Con postMessage, por si lo anterior no estuviera disponible. Ojo:
     *      un postMessage no se entrega en el acto, sino que se encola como
     *      una tarea del navegador. Y mientras el motor de Ren'Py corre en
     *      WebAssembly, el hilo que comparten iframe y página va tan justo que
     *      esas tareas se quedan esperando: era justo el motivo de que la
     *      cifra no se moviese hasta acabar el capítulo.
     */
    function avisarPagina() {
        if (window.parent === window) {
            return;
        }

        var cifra = (saldo === null) ? 0 : saldo;

        try {
            if (typeof window.parent.actualizarPA === 'function') {
                window.parent.actualizarPA(cifra);
                return;
            }
        } catch (error) {
            /* Otro origen, o la página aún no ha montado su guion. */
        }

        try {
            window.parent.postMessage(
                {fuente: 'tfg-pa', saldo: cifra},
                window.location.origin
            );
        } catch (error) {
            /* La página de al lado no escucha: no es grave. */
        }
    }

    // ---------------------------------------------------------------------
    // ---------------------------------------------------------------------
    // Cartel de "sin PA"
    // ---------------------------------------------------------------------


    // Textos traducidos que deja la página de fuera (index.html); si no
    // están (el juego abierto suelto), los de siempre, en español.
    function texto(clave, porDefecto) {
        try {
            var textos = window.parent && window.parent.TEXTOS_JUEGO;
            return (textos && textos[clave]) || porDefecto;
        } catch (e) {
            return porDefecto;
        }
    }

    var cartel = null;
    var vigiaModo = null;

    /* Los colores del cartel, los mismos que los de los carteles de la web
     * (base.html): panel azul marino de noche, blanco lavanda de día. La capa
     * de fuera ocupa toda la pantalla para que ningún clic llegue al juego. */
    var ESTILO_CARTEL =
        '#aviso-sin-pa{position:fixed;inset:0;z-index:9999;display:flex;' +
        'align-items:center;justify-content:center;padding:24px;' +
        'background:rgba(5,10,30,0.72);font-family:Arial, sans-serif}' +
        '#aviso-sin-pa .panel-sin-pa{width:100%;max-width:440px;box-sizing:border-box;' +
        'padding:26px 30px 24px;text-align:center;border-radius:14px;' +
        'background:linear-gradient(180deg,rgba(13,31,74,0.97) 0%,rgba(21,59,99,0.97) 100%);' +
        'border:1px solid #b23cff;box-shadow:0 10px 40px rgba(0,0,0,0.55)}' +
        '#aviso-sin-pa img{width:64px;height:64px;display:block;margin:0 auto 10px;' +
        'filter:drop-shadow(0 0 2px rgba(255,255,255,0.9)) drop-shadow(0 0 6px rgba(255,255,255,0.45))}' +
        '#aviso-sin-pa .titulo-sin-pa{font-size:21px;font-weight:bold;color:#ff69b4;margin-bottom:10px}' +
        '#aviso-sin-pa .texto-sin-pa{font-size:14.5px;line-height:1.6;color:#e6ecf7}' +
        '#aviso-sin-pa.dia .panel-sin-pa{background:linear-gradient(180deg,' +
        'rgba(255,255,255,0.98) 0%,rgba(244,240,253,0.98) 100%);border-color:#ff69b4;' +
        'box-shadow:0 10px 40px rgba(20,30,60,0.35)}' +
        '#aviso-sin-pa.dia img{filter:none}' +
        '#aviso-sin-pa.dia .titulo-sin-pa{color:#d6157a}' +
        '#aviso-sin-pa.dia .texto-sin-pa{color:#13254d}';

    // El modo lo marca la página de fuera (html data-modo="dia"). Si el juego
    // está abierto suelto, el que se guardó en este navegador; sin nada, día.
    function raizDeFuera() {
        try {
            if (window.parent && window.parent !== window) {
                return window.parent.document.documentElement;
            }
        } catch (e) { /* otra web: no se puede mirar */ }
        return null;
    }

    function esDeDia() {
        var raiz = raizDeFuera();
        if (raiz) {
            return raiz.getAttribute('data-modo') === 'dia';
        }
        try {
            return localStorage.getItem('perfil-modo') !== 'noche';
        } catch (e) {
            return true;
        }
    }

    // El frasco de los PA: el mismo dibujo que el contador de la página de
    // fuera. Si no se encuentra, la ruta de siempre.
    function iconoPA() {
        try {
            var icono = window.parent.document.querySelector('.pa-icono');
            if (icono && icono.src) {
                return icono.src;
            }
        } catch (e) { /* sin página de fuera */ }
        return '/static/juego_app/img/favicon/icono-192.png';
    }

    function pintarModoCartel() {
        if (cartel) {
            cartel.classList.toggle('dia', esDeDia());
        }
    }

    function pintarCartel(visible) {
        if (visible && !cartel) {
            if (!document.getElementById('estilo-aviso-sin-pa')) {
                var estilo = document.createElement('style');
                estilo.id = 'estilo-aviso-sin-pa';
                estilo.textContent = ESTILO_CARTEL;
                document.head.appendChild(estilo);
            }
            cartel = document.createElement('div');
            cartel.setAttribute('id', 'aviso-sin-pa');
            cartel.innerHTML =
                '<div class="panel-sin-pa">' +
                '<img alt="">' +
                '<div class="titulo-sin-pa"></div>' +
                '<div class="texto-sin-pa"></div>' +
                '</div>';
            var panel = cartel.firstChild;
            panel.children[0].src = iconoPA();
            // Con textContent, no dentro del HTML: el texto traducido viene de
            // fuera y así no puede colar etiquetas.
            panel.children[1].textContent = texto('sin_pa_titulo', 'Te has quedado sin PA');
            panel.children[2].textContent = texto('sin_pa_texto',
                'No puedes avanzar más en la historia por hoy. Vuelve a ' +
                'conectarte mañana y recibirás tus Puntos de Acción del día.');
            pintarModoCartel();
            document.body.appendChild(cartel);
            // Si cambia el sol/la luna de arriba con el cartel abierto, el
            // cartel cambia con ella.
            var raiz = raizDeFuera();
            if (raiz && window.MutationObserver) {
                vigiaModo = new MutationObserver(pintarModoCartel);
                vigiaModo.observe(raiz, { attributes: true, attributeFilter: ['data-modo'] });
            }
        } else if (!visible && cartel) {
            if (vigiaModo) {
                vigiaModo.disconnect();
                vigiaModo = null;
            }
            cartel.parentNode.removeChild(cartel);
            cartel = null;
        }
    }

    // ---------------------------------------------------------------------
    // Subida de lo gastado
    // ---------------------------------------------------------------------

    function reintentarMasTarde() {
        if (temporizador !== null) {
            return;
        }
        temporizador = window.setTimeout(function () {
            temporizador = null;
            enviarPendientes();
        }, CONFIG.msReintento);
    }

    /* Comunica al servidor los PA que quedan por descontar.
     *
     * Se llama en el acto, en la misma llamada en la que el juego cobra, y no
     * desde un temporizador. Es deliberado: dentro de la build de Ren'Py el
     * motor corre en WebAssembly y puede tener el bucle de eventos ocupado
     * largos ratos, así que un setTimeout puede tardar mucho en saltar. Y si
     * mientras tanto la página navega a otro sitio (al terminar un capítulo,
     * por ejemplo), lo que estuviera esperando se pierde.
     *
     * Una novela visual son unos pocos clics por minuto, así que una petición
     * por línea no es ningún problema. A cambio, la cifra de la cabecera baja
     * línea a línea en vez de a saltos.
     */
    function enviarPendientes() {
        if (subiendo || pendientes <= 0) {
            return;
        }

        if (!usuarioId()) {
            // Todavía no se sabe de quién es la partida, y el servidor
            // rechaza los gastos que no digan la cuenta. Se vuelve a
            // preguntar: al llegar la respuesta se reintenta esto solo.
            pedirSaldo();
            return;
        }

        var cantidad = pendientes;
        pendientes = 0;
        subiendo = true;

        fetch(CONFIG.urlGastar, {
            method: 'POST',
            credentials: 'same-origin',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': obtenerCookie('csrftoken') || ''
            },
            body: JSON.stringify({usuario_id: usuarioId(), cantidad: cantidad})
        })
        .then(function (respuesta) { return respuesta.json(); })
        .then(function (datos) {
            subiendo = false;

            if (!datos.ok) {
                // Se devuelven a la cola para reintentarlo: si no, el jugador
                // avanzaría gratis cada vez que fallase una petición.
                pendientes += cantidad;
                fallos += 1;
                log('el servidor ha rechazado el gasto:', datos.error,
                    '- van', fallos, 'fallos seguidos y', pendientes,
                    'PA sin comunicar');
                reintentarMasTarde();
                return;
            }

            fallos = 0;
            enviados += cantidad;
            // Manda el servidor, no el contador de aquí.
            aplicarSaldo(datos.saldo);

            if (pendientes > 0) {
                enviarPendientes();
            }
        })
        .catch(function () {
            subiendo = false;
            pendientes += cantidad;
            fallos += 1;
            log('no se ha podido comunicar el gasto;', pendientes,
                'PA sin comunicar');
            reintentarMasTarde();
        });
    }

    function aplicarSaldo(nuevo) {
        saldo = nuevo;
        pintarCartel(saldo <= 0);
        avisarPagina();
        if (saldo <= 0 && !avisoDado) {
            avisoDado = true;
            log('sin PA: el juego deja de avanzar');
        } else if (saldo > 0) {
            avisoDado = false;
        }
    }

    // ---------------------------------------------------------------------
    // Cobro de cada paso
    // ---------------------------------------------------------------------

    /* Descuenta PA. La llama Ren'Py, nunca un manejador de clic.
     *
     * Se expone como window.pa_cobrar para que el guion del juego pueda
     * invocarla con emscripten.run_script (ver pa.rpy). Cada línea de diálogo
     * nueva que muestra el juego llega aquí como un pa_cobrar(1).
     */
    function cobrarDesdeElJuego(cantidad) {
        if (ES_RELECTURA) {
            return;   // Releer es gratis: ni se descuenta ni se comunica.
        }

        cantidad = parseInt(cantidad, 10);
        if (isNaN(cantidad) || cantidad <= 0) {
            cantidad = 1;
        }

        // Se registra en cuanto entra, antes de tocar nada: es lo que dice si
        // el juego avisa línea a línea o si guarda los avisos para el final.
        log('el juego cobra', cantidad, '| saldo aqui:', saldo,
            '| cabecera enganchada:',
            (function () {
                try {
                    return typeof window.parent.actualizarPA === 'function';
                } catch (error) {
                    return 'inaccesible';
                }
            })());

        if (saldo === null) {
            // Caso raro desde que el saldo se lee de la cabecera al arrancar
            // (ver sembrarDesdeLaPagina). Se apunta el gasto igual: el
            // servidor, que es quien manda, lo descontará de lo que haya.
            pendientes += cantidad;
            cobrados += cantidad;
            enviarPendientes();
            return;
        }

        // Nunca por debajo de cero en la cuenta de aquí; el servidor hace lo
        // mismo por su lado.
        var descontables = Math.min(cantidad, saldo);
        saldo -= descontables;
        cobrados += descontables;
        pendientes += descontables;

        avisarPagina();
        pintarCartel(saldo <= 0);
        enviarPendientes();
    }

    // Lo que el guion de Ren'Py llama desde dentro del juego.
    window.pa_cobrar = cobrarDesdeElJuego;

    function bloquear(evento) {
        // Las tres a la vez: preventDefault para lo que el navegador haría
        // por su cuenta, y las dos de propagación para que no llegue ni a los
        // oyentes que SDL tiene puestos en el propio canvas.
        evento.preventDefault();
        evento.stopPropagation();
        if (evento.stopImmediatePropagation) {
            evento.stopImmediatePropagation();
        }
    }

    /* ¿Este evento es un intento de jugar?
     *
     * Ojo con la trampa: la build de Ren'Py pinta un <div id="overlayDiv">
     * colocado en absoluto, con el 100% de ancho y alto, JUSTO ENCIMA del
     * <canvas>. Los clics del jugador caen en ese div, no en el canvas, así
     * que exigir que el destino fuese un <canvas> descartaba absolutamente
     * todos los clics y no se cobraba ni uno.
     *
     * Por eso la regla es al revés: dentro de este iframe todo es el juego,
     * salvo las dos cosas que no son avanzar en la historia.
     */
    function esDelJuego(evento) {
        var destino = evento.target;
        if (!destino) {
            return false;
        }

        // 1. El cartel de "sin PA", que se pinta por encima de todo.
        if (cartel && (destino === cartel || cartel.contains(destino))) {
            return false;
        }

        // 2. El formulario de texto de Ren'Py (cuando el juego pide escribir
        //    algo, por ejemplo el nombre del personaje). Teclear ahí no es
        //    pasar de línea, y cobrarlo por letra sería absurdo.
        var entrada = document.getElementById('inputDiv');
        if (entrada && entrada.contains(destino)) {
            return false;
        }

        return true;
    }

    /* Único cometido de los manejadores de entrada: cortar el paso cuando no
     * quedan PA.
     *
     * Ya no cobran nada. Cobrar por clic era el error de la versión anterior:
     * un clic en el escenario mientras hay una pregunta en pantalla no hace
     * avanzar la historia, y aun así descontaba. Ahora el cobro lo dispara
     * Ren'Py cuando aparece una línea nueva, que es el único momento en el que
     * la historia ha avanzado de verdad.
     *
     * Con el saldo a cero se paran TODOS los eventos de entrada, incluidos los
     * de soltar el botón: si a SDL le llegase un "botón soltado" de un "botón
     * pulsado" que nunca vio, se quedaría con el ratón en un estado raro.
     */
    function pulsacionQueSoloBloquea(evento) {
        if (ES_RELECTURA) {
            // Sin PA de por medio no hay nada que cortar: quedarse a cero no
            // debe impedir releer algo que ya está pagado.
            return;
        }
        if (saldo !== null && saldo <= 0 && esDelJuego(evento)) {
            bloquear(evento);
            pintarCartel(true);
        }
    }

    function alTeclear(evento) {
        if (ES_RELECTURA) {
            return;
        }
        if (CONFIG.teclasQueAvanzan.indexOf(evento.key) === -1) {
            return;
        }
        // Pulsar intro dentro del formulario de texto de Ren'Py es enviar lo
        // escrito, no pasar de línea.
        if (!esDelJuego(evento)) {
            return;
        }
        // Tampoco cobra: si la tecla hace avanzar, saldrá una línea nueva y
        // será Ren'Py quien lo diga. Aquí sólo se corta el paso a cero.
        if (saldo !== null && saldo <= 0) {
            bloquear(evento);
            pintarCartel(true);
        }
    }

    // ---------------------------------------------------------------------
    // Arranque
    // ---------------------------------------------------------------------

    /* Coge el saldo y la cuenta de la propia página, en el acto.
     *
     * Django los deja escritos en window.PA_ESTADO al servir la página (ver
     * base.html). Como el iframe es del mismo origen, se pueden leer de forma
     * síncrona, sin una sola petición de red.
     *
     * Esto es lo que hace que el contador baje desde el primer clic. Antes se
     * esperaba a la respuesta de /api/pa/estado/, y esa respuesta es una tarea
     * aplazada del navegador: mientras el motor de Ren'Py corre, el hilo que
     * comparten iframe y página va tan justo que puede no atenderse hasta que
     * el capítulo acaba. Hasta entonces el guion no sabía el saldo y no
     * repintaba nada.
     */
    function sembrarDesdeLaPagina() {
        var inicial = null;

        try {
            inicial = window.parent && window.parent.PA_ESTADO;
        } catch (error) {
            return false;   // Otro origen: habrá que preguntar al servidor.
        }

        if (!inicial || typeof inicial.saldo !== 'number') {
            return false;
        }

        saldo = inicial.saldo;
        idUsuario = inicial.usuario_id;
        pintarCartel(saldo <= 0);
        log('saldo tomado de la pagina:', saldo);
        return true;
    }

    function pedirSaldo() {
        fetch(CONFIG.urlEstado, {
            method: 'GET',
            credentials: 'same-origin',
            headers: {'Accept': 'application/json'}
        })
        .then(function (respuesta) { return respuesta.json(); })
        .then(function (datos) {
            if (datos.ok) {
                idUsuario = datos.usuario_id;
                aplicarSaldo(datos.saldo);
                log('v' + VERSION + ' listo. Saldo inicial:', datos.saldo);
                // Si se cobró algo antes de saber la cuenta, ahora ya se puede
                // comunicar.
                enviarPendientes();
            }
        })
        .catch(function () {
            // El juego sigue jugándose y los gastos se siguen apuntando y
            // subiendo: el saldo de verdad lo lleva el servidor, y la cabecera
            // de la web lo pregunta por su cuenta cada dos segundos. Lo único
            // que falta aquí es la cifra de partida con la que decidir si hay
            // que bloquear la entrada, y llega en la primera subida.
            log('AVISO: no se ha podido consultar el saldo inicial');
        });
    }

    // La página de alrededor avisa cuando se cambia el saldo a mano desde el
    // contador de la cabecera (modo de pruebas).
    window.addEventListener('message', function (evento) {
        if (evento.origin !== window.location.origin) {
            return;
        }
        var datos = evento.data || {};
        if (datos.fuente === 'tfg-pa-cambiado' && typeof datos.saldo === 'number') {
            saldo = datos.saldo;
            pintarCartel(saldo <= 0);
            log('saldo cambiado a mano:', saldo);
        }
    });

    // true = fase de captura. Es lo que hace que estos oyentes vayan por
    // delante de los que SDL pone en el canvas, y por tanto que se pueda
    // cortar el evento antes de que el juego lo reciba.
    //
    // Se vigilan las tres familias de eventos porque no todas las versiones
    // de SDL escuchan las mismas: las de puntero (las actuales), las de ratón
    // (las de siempre) y las táctiles. Cobrar sólo se cobra una vez por clic;
    // del resto se aprovecha nada más el bloqueo.
    window.addEventListener('pointerdown', pulsacionQueSoloBloquea, true);
    window.addEventListener('pointerup', pulsacionQueSoloBloquea, true);
    window.addEventListener('mousedown', pulsacionQueSoloBloquea, true);
    window.addEventListener('mouseup', pulsacionQueSoloBloquea, true);
    window.addEventListener('touchstart', pulsacionQueSoloBloquea, true);
    window.addEventListener('touchend', pulsacionQueSoloBloquea, true);
    window.addEventListener('keydown', alTeclear, true);

    // Antes de irse, se sube lo que quede sin comunicar. sendBeacon sobrevive
    // a la descarga de la página, que fetch no garantiza.
    window.addEventListener('pagehide', function () {
        if (pendientes <= 0 || !navigator.sendBeacon) {
            return;
        }
        try {
            // Va como formulario y no como JSON porque sendBeacon no admite
            // cabeceras, así que el testigo CSRF tiene que viajar dentro del
            // cuerpo. Es lo mismo que hace sync_partida.js al descargar la
            // página.
            var formulario = new FormData();
            formulario.append('csrfmiddlewaretoken', obtenerCookie('csrftoken') || '');
            formulario.append('usuario_id', usuarioId());
            formulario.append('cantidad', pendientes);
            navigator.sendBeacon(CONFIG.urlGastar, formulario);
            pendientes = 0;
        } catch (error) {
            /* Si no se puede, se pierden unos pocos PA a favor del jugador. */
        }
    });

    log('v' + VERSION + ' cargado' +
        (ES_RELECTURA ? ' | relectura: no se cobran PA' : ''));

    // Primero lo inmediato; la consulta al servidor queda sólo como respaldo
    // por si la página no hubiera dejado el saldo (por ejemplo, abriendo el
    // juego fuera de la web).
    if (!sembrarDesdeLaPagina()) {
        pedirSaldo();
    }
})();
