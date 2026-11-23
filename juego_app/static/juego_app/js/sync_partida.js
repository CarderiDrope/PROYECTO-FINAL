/* =========================================================================
 * sync_partida.js
 *
 * Enlaza el directorio de guardado de la build web de Ren'Py con la cuenta
 * del usuario en Django, al estilo de Eldarya o Corazón de Melón: el jugador
 * entra, continúa donde lo dejó y su progreso viaja con la cuenta, no con el
 * navegador.
 *
 * Cómo funciona
 * -------------
 * La build web de Ren'Py monta un sistema de ficheros IDBFS (respaldado por
 * IndexedDB) en /home/web_user/.renpy y escribe ahí las ranuras de guardado.
 * Este script:
 *
 *   1. Antes de arrancar el motor, pide la instantánea del servidor.
 *   2. En Module.onRuntimeInitialized (cuando IDBFS ya está montado y
 *      sincronizado, pero antes de que corra main()) vuelca esos ficheros en
 *      el sistema de ficheros virtual, de modo que Ren'Py los ve al escanear.
 *   3. Mientras se juega, vigila el directorio de guardado y sube al servidor
 *      cada cambio que produce el autoguardado de Ren'Py.
 *
 * Este fichero debe cargarse desde el index.html de la build ANTES de
 * renpy-pre.js / renpy.js. Ver la sección "Arranque" al final.
 * ========================================================================= */

(function () {
    'use strict';

    // --------------------------------------------------------------------- //
    // Configuración
    // --------------------------------------------------------------------- //

    var personalizada = window.CONFIG_PARTIDA || {};

    var CONFIG = {
        // Debe coincidir con config.save_directory de game/options.rpy.
        directorioGuardado: personalizada.directorioGuardado
            || 'TFG_Videojuego-1783588861',
        raizRenpy: '/home/web_user/.renpy',

        urlCargar: personalizada.urlCargar || '/api/partida/cargar/',
        urlGuardar: personalizada.urlGuardar || '/api/partida/guardar/',

        // Sección de capítulos: a dónde se vuelve al terminar uno, y a dónde
        // se avisa de que ha quedado completado.
        urlCapitulos: personalizada.urlCapitulos || '/la-botica/capitulos/',
        urlCompletarCapitulo: personalizada.urlCompletarCapitulo
            || '/api/capitulos/completar/',

        // Fin de una repetición libre: no marca nada como completado, sólo
        // tira el guardado de la relectura.
        urlTerminarLibre: personalizada.urlTerminarLibre
            || '/api/partida/libre/terminar/',

        // Compensación en PA cuando al jugador se le ha ido el progreso
        // porque hemos tocado el capítulo que tenía a medias.
        urlBonificacionRehacer: personalizada.urlBonificacionRehacer
            || '/api/pa/bonificacion-rehacer/',

        // Fichas de la biblioteca que se descubren en una escena concreta
        // (las que tienen clave). El juego avisa al pasar por la escena.
        urlDescubrir: personalizada.urlDescubrir
            || '/api/biblioteca/descubrir/',

        // Decisiones que cambian el Love-o-metro de un personaje.
        urlAprecio: personalizada.urlAprecio
            || '/api/biblioteca/aprecio/',

        // Objetos que se cogen o se gastan en una escena concreta.
        urlCogerObjeto: personalizada.urlCogerObjeto
            || '/api/inventario/coger/',
        urlGastarObjeto: personalizada.urlGastarObjeto
            || '/api/inventario/gastar/',

        // Version que tiene ahora mismo cada capitulo. Con esto la web sabe
        // cuales han cambiado desde que el jugador los termino.
        urlFirmasCapitulos: personalizada.urlFirmasCapitulos
            || '/api/capitulos/firmas/',

        // Red de seguridad: cada cuánto se mira el directorio por si el aviso
        // directo de Ren'Py (ver engancharAvisoDeGuardado) no llegase.
        msVigilancia: 1000,
        // Espera tras detectar un cambio, para agrupar escrituras seguidas:
        // Ren'Py escribe la ranura y el "persistent" una detrás de otra.
        msAgrupacion: 150,
        // Tiempo mínimo entre dos subidas al servidor.
        msEntreSubidas: 500,
        // A partir de aquí se avisa al jugador de que se está guardando. Si la
        // subida acaba antes, no se enseña nada: el indicador no parpadea.
        msAvisarGuardando: 400,
        // Reintentos de una subida fallida antes de rendirse.
        reintentos: 3,
    };

    /**
     * En qué partida se está jugando: la de siempre o una repetición libre.
     *
     * Viaja en la URL de este iframe, como el capítulo. De él dependen tres
     * cosas: de qué fichero se descarga el progreso, en cuál se guarda, y qué
     * ocurre al llegar al final del capítulo.
     */
    var MODO = (function () {
        try {
            return new URLSearchParams(window.location.search)
                .get('modo') === 'libre' ? 'libre' : 'oficial';
        } catch (error) {
            return 'oficial';
        }
    })();

    var ES_LIBRE = (MODO === 'libre');

    /*
     * De quién son los guardados que hay en el navegador.
     *
     * Lleva el modo dentro a propósito. Ren'Py guarda en un único directorio
     * del navegador, así que la partida real y la relectura usan el mismo
     * sitio y hay que vaciarlo al pasar de una a otra.
     *
     * Con el modo en la clave, ese cambio se ve como "estos guardados no son
     * míos" y se limpian solos, que es justo lo que hace falta. Sin él, una
     * repetición libre recién abierta arrancaría con la partida buena cargada
     * (el servidor no manda nada, y sin progreso previo el guion no limpiaba
     * nada), y el jugador se encontraría su historia en vez del capítulo.
     */
    var CLAVE_PROPIETARIO = 'tfg_partida_propietario';

    function propietarioActual(usuario) {
        return String(usuario) + ':' + MODO;
    }

    /**
     * Capítulo que la web pide empezar, si es que pide alguno.
     *
     * Viaja en la URL de este iframe porque la página del juego es un fichero
     * estático: Django no puede escribir dentro de ella. Se deja en una
     * variable global para que el guion de Ren'Py la lea con
     * emscripten.run_script_string (ver capitulo_pedido en script.rpy).
     */
    window.CAPITULO_PEDIDO = (function () {
        try {
            return new URLSearchParams(window.location.search)
                .get('capitulo') || '';
        } catch (error) {
            return '';
        }
    })();

    // --------------------------------------------------------------------- //
    // Utilidades
    // --------------------------------------------------------------------- //

    function log() {
        var args = Array.prototype.slice.call(arguments);
        args.unshift('[partida]');
        console.log.apply(console, args);
    }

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

    function obtenerCookie(nombre) {
        if (!document.cookie) {
            return null;
        }
        var cookies = document.cookie.split(';');
        for (var i = 0; i < cookies.length; i++) {
            var cookie = cookies[i].trim();
            if (cookie.indexOf(nombre + '=') === 0) {
                return decodeURIComponent(cookie.substring(nombre.length + 1));
            }
        }
        return null;
    }

    /** Avisa a la página que contiene el iframe para que pinte el indicador. */
    function avisarPagina(estado, extra) {
        var mensaje = { fuente: 'tfg-partida', estado: estado };
        for (var clave in (extra || {})) {
            if (Object.prototype.hasOwnProperty.call(extra, clave)) {
                mensaje[clave] = extra[clave];
            }
        }
        try {
            window.parent.postMessage(mensaje, window.location.origin);
        } catch (error) {
            /* La página contenedora no está disponible: no es crítico. */
        }
    }

    function aBase64(bytes) {
        var binario = '';
        var trozo = 0x8000;
        for (var i = 0; i < bytes.length; i += trozo) {
            binario += String.fromCharCode.apply(
                null, bytes.subarray(i, i + trozo)
            );
        }
        return btoa(binario);
    }

    function desdeBase64(texto) {
        var binario = atob(texto);
        var bytes = new Uint8Array(binario.length);
        for (var i = 0; i < binario.length; i++) {
            bytes[i] = binario.charCodeAt(i);
        }
        return bytes;
    }

    /** Hash FNV-1a: sirve para no subir dos veces el mismo contenido. */
    function huella(texto) {
        var h = 0x811c9dc5;
        for (var i = 0; i < texto.length; i++) {
            h ^= texto.charCodeAt(i);
            h = (h + (h << 1) + (h << 4) + (h << 7) + (h << 8) + (h << 24)) >>> 0;
        }
        return h.toString(16);
    }

    function leerAlmacen(clave) {
        try {
            return window.localStorage.getItem(clave);
        } catch (error) {
            return null;
        }
    }

    function escribirAlmacen(clave, valor) {
        try {
            window.localStorage.setItem(clave, valor);
        } catch (error) {
            /* Modo incógnito o almacenamiento lleno: se puede seguir jugando. */
        }
    }

    // --------------------------------------------------------------------- //
    // Acceso al sistema de ficheros de Emscripten
    // --------------------------------------------------------------------- //

    function fs() {
        return (window.Module && window.Module.FS) || window.FS || null;
    }

    /**
     * Las dos carpetas que hay que sincronizar dentro del IDBFS de Ren'Py:
     *
     *  - "saves":  ~/.renpy/<config.save_directory>, con las ranuras de
     *    guardado y el fichero "persistent".
     *  - "tokens": ~/.renpy/tokens, con la clave con la que Ren'Py firma esos
     *    ficheros. Si la clave no viaja con la cuenta, al entrar desde otro
     *    navegador la firma no cuadra y Ren'Py descarta "persistent" en
     *    silencio (ver load_persistent en renpy/persistent.py), con lo que el
     *    jugador perdería lo que llevara desbloqueado.
     */
    var ZONAS = ['saves', 'tokens'];

    function rutaZona(zona) {
        if (zona === 'tokens') {
            return CONFIG.raizRenpy + '/tokens';
        }
        return CONFIG.raizRenpy + '/' + CONFIG.directorioGuardado;
    }

    /**
     * ¿Es un fichero que tiene sentido sincronizar?
     *
     * Sí: las ranuras de guardado (auto-1-LT1.save, 1-1-LT1.save, quick-...),
     * "persistent" y la clave de firma.
     * No: los _tracesave-*.save de depuración ni navigation.json, que sólo
     * interesan al editor de Ren'Py.
     */
    function esSincronizable(zona, nombre) {
        if (zona === 'tokens') {
            return nombre === 'security_keys.txt';
        }
        if (nombre === 'persistent') {
            return true;
        }
        return /\.save$/.test(nombre) && nombre.charAt(0) !== '_';
    }

    function crearZona(zona) {
        var sistema = fs();
        var ruta = rutaZona(zona);
        if (sistema.analyzePath(ruta).exists) {
            return;
        }
        if (typeof sistema.mkdirTree === 'function') {
            sistema.mkdirTree(ruta);
            return;
        }
        var partes = ruta.split('/').filter(Boolean);
        var acumulada = '';
        for (var i = 0; i < partes.length; i++) {
            acumulada += '/' + partes[i];
            if (!sistema.analyzePath(acumulada).exists) {
                sistema.mkdir(acumulada);
            }
        }
    }

    /**
     * Todo lo sincronizable que hay ahora mismo en el navegador, como
     * [{zona, nombre, ruta}]. El orden (zona, y dentro nombre alfabético) es
     * siempre el mismo: así la huella del contenido es comparable con la que
     * devuelve el servidor y no se re-suben instantáneas idénticas.
     */
    function listarSincronizables() {
        var sistema = fs();
        if (!sistema) {
            return [];
        }

        var encontrados = [];
        ZONAS.forEach(function (zona) {
            var ruta = rutaZona(zona);
            if (!sistema.analyzePath(ruta).exists) {
                return;
            }
            sistema.readdir(ruta).sort().forEach(function (nombre) {
                if (nombre === '.' || nombre === '..') {
                    return;
                }
                if (esSincronizable(zona, nombre)) {
                    encontrados.push({
                        zona: zona,
                        nombre: nombre,
                        ruta: ruta + '/' + nombre
                    });
                }
            });
        });
        return encontrados;
    }

    var volcadoEnCurso = false;
    var volcadoPendiente = false;

    /**
     * Vuelca el sistema de ficheros virtual a IndexedDB, si se puede.
     *
     * Emscripten avisa por consola ("N FS.syncfs operations in flight at
     * once") cuando se solapan varios volcados, y Ren'Py ya hace los suyos
     * por su cuenta. Aquí se deja como mucho uno en vuelo y se encola el
     * siguiente, para no añadir ruido ni trabajo de más.
     */
    function persistirEnNavegador() {
        var sistema = fs();
        if (!sistema || typeof sistema.syncfs !== 'function') {
            return;
        }

        if (volcadoEnCurso) {
            volcadoPendiente = true;
            return;
        }

        volcadoEnCurso = true;
        try {
            sistema.syncfs(false, function () {
                volcadoEnCurso = false;
                if (volcadoPendiente) {
                    volcadoPendiente = false;
                    persistirEnNavegador();
                }
            });
        } catch (error) {
            // Sin IDBFS montado todavía: se sincronizará más adelante.
            volcadoEnCurso = false;
        }
    }

    /** Firma barata: zona, nombre, tamaño y fecha de cada fichero. */
    function firmaDirectorio() {
        var sistema = fs();
        if (!sistema) {
            return '';
        }
        var partes = [];
        listarSincronizables().forEach(function (archivo) {
            try {
                var info = sistema.stat(archivo.ruta);
                partes.push(archivo.zona + '/' + archivo.nombre + ':' +
                            info.size + ':' + new Date(info.mtime).getTime());
            } catch (error) {
                /* El fichero ha desaparecido entre readdir y stat. */
            }
        });
        return partes.join('|');
    }

    /** Lee lo guardado en el navegador y lo convierte en instantánea enviable. */
    /* Le añade el modo a la instantánea antes de mandarla.
     *
     * Es lo que decide en qué fichero escribe el servidor. Va en el cuerpo y
     * no en la URL para que viaje igual por las dos vías de subida: la normal
     * y la de emergencia al cerrar la pestaña, que no puede poner cabeceras
     * pero sí campos.
     */
    function conModo(instantanea) {
        // Devuelve una COPIA. Si modificase la original, el modo entraría en
        // el calculo de la huella que sirve para no volver a subir lo mismo,
        // y esa huella dejaria de cuadrar con la que se guardo al descargar.
        var copia = {};
        for (var clave in instantanea) {
            if (Object.prototype.hasOwnProperty.call(instantanea, clave)) {
                copia[clave] = instantanea[clave];
            }
        }
        copia.modo = MODO;
        return copia;
    }

    function construirInstantanea() {
        var sistema = fs();
        var archivos = [];

        listarSincronizables().forEach(function (archivo) {
            try {
                archivos.push({
                    zona: archivo.zona,
                    nombre: archivo.nombre,
                    datos: aBase64(sistema.readFile(archivo.ruta))
                });
            } catch (error) {
                log('No se ha podido leer', archivo.ruta, error);
            }
        });

        // La cuenta va grabada dentro de la propia instantánea. El servidor la
        // compara con la sesión antes de escribir nada: si esta pestaña lleva
        // abierta desde antes de un cambio de cuenta, su partida se rechaza en
        // vez de aterrizar en la cuenta equivocada.
        return { formato: 1, usuario_id: usuarioSesion, archivos: archivos };
    }

    /**
     * Escribe la instantánea del servidor en el sistema de ficheros virtual.
     * Para las ranuras de guardado manda el servidor: las que no aparecen en
     * la instantánea se borran, de modo que un reinicio hecho en otro
     * dispositivo no "reviva" aquí. La clave de firma sólo se sobrescribe, no
     * se borra: perderla dejaría ilegible el "persistent" que la acompaña.
     */
    function restaurarInstantanea(archivos) {
        var sistema = fs();

        ZONAS.forEach(crearZona);

        var esperados = {};
        archivos.forEach(function (archivo) {
            esperados[(archivo.zona || 'saves') + '/' + archivo.nombre] = true;
        });

        listarSincronizables().forEach(function (archivo) {
            if (archivo.zona === 'tokens') {
                return;
            }
            if (!esperados[archivo.zona + '/' + archivo.nombre]) {
                try {
                    sistema.unlink(archivo.ruta);
                } catch (error) {
                    log('No se ha podido borrar el guardado obsoleto', archivo.ruta);
                }
            }
        });

        var escritos = 0;
        archivos.forEach(function (archivo) {
            var ruta = rutaZona(archivo.zona || 'saves') + '/' + archivo.nombre;
            try {
                sistema.writeFile(ruta, desdeBase64(archivo.datos));
                escritos++;
            } catch (error) {
                log('No se ha podido restaurar', ruta, error);
            }
        });

        // Persistir en IndexedDB es opcional (el servidor es la fuente de
        // verdad), pero evita perder la partida si la red cae a mitad.
        persistirEnNavegador();

        return escritos;
    }

    /** Borra recursivamente todo lo que haya dentro de una carpeta. */
    function borrarTodoEn(ruta) {
        var sistema = fs();

        if (!sistema.analyzePath(ruta).exists) {
            return;
        }

        sistema.readdir(ruta).forEach(function (nombre) {
            if (nombre === '.' || nombre === '..') {
                return;
            }
            var hijo = ruta + '/' + nombre;
            try {
                if (sistema.isDir(sistema.stat(hijo).mode)) {
                    borrarTodoEn(hijo);
                    sistema.rmdir(hijo);
                } else {
                    sistema.unlink(hijo);
                }
            } catch (error) {
                log('No se ha podido borrar', hijo, error);
            }
        });
    }

    /**
     * Deja el navegador como recién estrenado: ni guardados, ni clave, ni
     * nada de la cuenta anterior.
     *
     * Vacía las carpetas ENTERAS a propósito, sin filtrar por
     * esSincronizable(). Ese filtro decide qué viaja al servidor y deja fuera
     * los ficheros que empiezan por "_" (los "_tracesave-N-LT1.save" que Ren'Py
     * escribe por su cuenta) y el fichero "sync". Usarlo también para limpiar
     * era el fallo: al cambiar de cuenta se borraban las ranuras visibles pero
     * sobrevivían esos otros ficheros del jugador anterior, y el motor
     * acababa reanudando su partida.
     */
    function vaciarGuardadosLocales() {
        var sistema = fs();
        if (!sistema) {
            return;
        }
        ZONAS.forEach(function (zona) {
            borrarTodoEn(rutaZona(zona));
        });
        persistirEnNavegador();
    }

    // --------------------------------------------------------------------- //
    // Estado del sincronizador
    // --------------------------------------------------------------------- //

    var sesionValida = true;      // pasa a false si el servidor responde 401
    var usuarioSesion = null;     // cuenta dueña de la partida de esta pestaña
    var ultimaHuella = null;      // contenido de la última subida aceptada
    var ultimaFirma = null;       // firma del directorio ya procesada
    var subidaEnCurso = false;
    var subidaPendiente = false;
    var quedaTrabajoSinSubir = false;  // una subida falló y hay que reintentar
    var momentoUltimaSubida = 0;
    var temporizadorAgrupacion = null;
    var temporizadorAvisoGuardando = null;

    /**
     * Apaga la sincronización de esta pestaña de forma definitiva.
     *
     * Se usa en cuanto deja de poder garantizarse de qué cuenta es la partida
     * que hay en el navegador. Seguir subiendo a ciegas es justo lo que metía
     * el progreso de un jugador en la cuenta de otro.
     */
    function detenerSincronizacion(estado, extra) {
        sesionValida = false;
        clearTimeout(temporizadorAgrupacion);
        clearTimeout(temporizadorAvisoGuardando);
        avisarPagina(estado, extra);
    }

    // --------------------------------------------------------------------- //
    // Descarga del progreso
    // --------------------------------------------------------------------- //

    function descargarProgreso() {
        var url = CONFIG.urlCargar + (ES_LIBRE ? '?modo=libre' : '');

        return fetch(url, {
            method: 'GET',
            credentials: 'same-origin',
            headers: { 'Accept': 'application/json' },
            cache: 'no-store',
        }).then(function (respuesta) {
            if (respuesta.status === 401) {
                sesionValida = false;
                avisarPagina('sin-sesion');
                return null;
            }
            if (!respuesta.ok || respuesta.redirected) {
                throw new Error('HTTP ' + respuesta.status);
            }
            return respuesta.json();
        }).catch(function (error) {
            log('No se ha podido descargar el progreso:', error.message);
            avisarPagina('error', { mensaje: texto('error_cargar', 'No se ha podido cargar tu partida.') });
            return null;
        });
    }

    // --------------------------------------------------------------------- //
    // Subida del progreso
    // --------------------------------------------------------------------- //

    function subirInstantanea(instantanea, intento) {
        intento = intento || 1;

        return fetch(CONFIG.urlGuardar, {
            method: 'POST',
            credentials: 'same-origin',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': obtenerCookie('csrftoken') || '',
            },
            body: JSON.stringify(conModo(instantanea)),
        }).then(function (respuesta) {
            if (respuesta.status === 401) {
                sesionValida = false;
                avisarPagina('sin-sesion');
                return null;
            }
            if (respuesta.status === 409) {
                // El navegador ha iniciado sesión con otra cuenta mientras
                // esta pestaña seguía jugando: lo que hay aquí ya no es suyo.
                log('La sesión del navegador ha cambiado de cuenta:',
                    'esta pestaña deja de guardar.');
                detenerSincronizacion('cuenta-cambiada');
                return null;
            }
            if (!respuesta.ok || respuesta.redirected) {
                throw new Error('HTTP ' + respuesta.status);
            }
            return respuesta.json();
        }).catch(function (error) {
            if (!sesionValida) {
                return null;
            }
            if (intento < CONFIG.reintentos) {
                var espera = 1000 * Math.pow(2, intento - 1);
                return new Promise(function (resolver) {
                    setTimeout(resolver, espera);
                }).then(function () {
                    return subirInstantanea(instantanea, intento + 1);
                });
            }
            log('Subida fallida definitivamente:', error.message);
            avisarPagina('error', {
                mensaje: texto('error_guardar', 'No se ha podido guardar tu progreso. Reintentando...'),
            });
            return null;
        });
    }

    function sincronizarAhora() {
        if (!sesionValida || !usuarioSesion || !fs()) {
            return;
        }

        if (subidaEnCurso) {
            subidaPendiente = true;
            return;
        }

        var desde = Date.now() - momentoUltimaSubida;
        if (desde < CONFIG.msEntreSubidas) {
            subidaPendiente = true;
            setTimeout(function () {
                if (subidaPendiente) {
                    subidaPendiente = false;
                    sincronizarAhora();
                }
            }, CONFIG.msEntreSubidas - desde);
            return;
        }

        var instantanea = construirInstantanea();
        if (!instantanea.archivos.length) {
            return;   // Ren'Py todavía no ha escrito nada.
        }

        // Se acaba de leer el directorio, así que se anota su firma. Da igual
        // si hemos llegado por el aviso de Ren'Py o por el sondeo: el otro
        // camino ya no volverá a disparar por este mismo cambio.
        ultimaFirma = firmaDirectorio();

        var serializada = JSON.stringify(instantanea);
        var huellaActual = huella(serializada);
        if (huellaActual === ultimaHuella) {
            return;   // Nada ha cambiado de verdad.
        }

        subidaEnCurso = true;
        momentoUltimaSubida = Date.now();

        // Guardar es ahora cuestión de milisegundos, así que anunciarlo de
        // inmediato sólo produciría un parpadeo constante en el indicador.
        // Sólo se avisa si la subida se está alargando de verdad.
        clearTimeout(temporizadorAvisoGuardando);
        temporizadorAvisoGuardando = setTimeout(function () {
            avisarPagina('guardando');
        }, CONFIG.msAvisarGuardando);

        subirInstantanea(instantanea).then(function (estado) {
            subidaEnCurso = false;
            clearTimeout(temporizadorAvisoGuardando);

            if (estado && estado.ok) {
                ultimaHuella = huellaActual;
                quedaTrabajoSinSubir = false;
                avisarPagina('guardado', {
                    version: estado.version,
                    cuando: estado.ultima_actualizacion,
                    archivos: estado.num_archivos,
                });
            } else if (sesionValida) {
                // No se ha podido guardar. Como ultimaHuella no se ha tocado,
                // la vigilancia volverá a intentarlo en el próximo ciclo aunque
                // el jugador no toque nada más.
                quedaTrabajoSinSubir = true;
            }

            if (subidaPendiente) {
                subidaPendiente = false;
                sincronizarAhora();
            }
        });
    }

    /** Guardado de emergencia al cerrar o esconder la pestaña. */
    function sincronizarConBeacon() {
        if (!sesionValida || !usuarioSesion || !fs() || !navigator.sendBeacon) {
            return;
        }

        var instantanea = construirInstantanea();
        if (!instantanea.archivos.length) {
            return;
        }

        var serializada = JSON.stringify(instantanea);
        if (huella(serializada) === ultimaHuella) {
            return;
        }

        // sendBeacon no admite cabeceras, así que el token CSRF viaja como
        // campo del formulario, que es la otra forma que acepta Django.
        var formulario = new FormData();
        formulario.append('csrfmiddlewaretoken', obtenerCookie('csrftoken') || '');
        // Se manda la version con el modo, pero la huella se calculo sobre
        // la de sin: asi las dos vias comparan siempre lo mismo.
        formulario.append('snapshot', JSON.stringify(conModo(instantanea)));
        navigator.sendBeacon(CONFIG.urlGuardar, formulario);
    }

    // --------------------------------------------------------------------- //
    // Vigilancia del directorio de guardado
    // --------------------------------------------------------------------- //

    function comprobarCambios() {
        if (!sesionValida || !fs()) {
            return;
        }

        var firma = firmaDirectorio();
        if (!firma) {
            return;
        }
        if (firma === ultimaFirma && !quedaTrabajoSinSubir) {
            return;
        }
        ultimaFirma = firma;

        clearTimeout(temporizadorAgrupacion);
        temporizadorAgrupacion = setTimeout(sincronizarAhora, CONFIG.msAgrupacion);
    }

    /**
     * Engancha el aviso que da Ren'Py al guardar, para no depender del sondeo.
     *
     * Tras escribir una ranura, Ren'Py llama a FileLocation.sync(), que en la
     * build web acaba ejecutando literalmente esto (está dentro de renpy.wasm):
     *
     *     FS.syncfs(false, function(err) { ... })
     *
     * Como ese código resuelve FS en el ámbito global en el momento de la
     * llamada, basta con envolver FS.syncfs para enterarse en el acto de que
     * hay algo nuevo que subir. Es la diferencia entre reaccionar en unos
     * milisegundos o esperar al siguiente sondeo.
     *
     * El argumento distingue los dos sentidos: true vuelca DESDE IndexedDB
     * (sólo ocurre al arrancar) y false vuelca HACIA IndexedDB, que es el que
     * interesa.
     */
    function engancharAvisoDeGuardado() {
        var sistema = fs();

        if (!sistema || typeof sistema.syncfs !== 'function') {
            return false;
        }
        if (sistema.__avisoPartidaEnganchado) {
            return true;
        }

        var original = sistema.syncfs;

        sistema.syncfs = function (poblar) {
            if (poblar === false && !volcadoEnCurso) {
                clearTimeout(temporizadorAgrupacion);
                temporizadorAgrupacion = setTimeout(sincronizarAhora,
                                                    CONFIG.msAgrupacion);
            }
            return original.apply(this, arguments);
        };

        sistema.__avisoPartidaEnganchado = true;
        return true;
    }

    function arrancarVigilancia() {
        if (engancharAvisoDeGuardado()) {
            log('Aviso de guardado enganchado: la subida es inmediata.');
        } else {
            log('No se ha podido enganchar el aviso: se usará sólo el sondeo.');
        }

        setInterval(comprobarCambios, CONFIG.msVigilancia);

        document.addEventListener('visibilitychange', function () {
            if (document.visibilityState === 'hidden') {
                sincronizarConBeacon();
            } else {
                comprobarCambios();
            }
        });

        window.addEventListener('pagehide', sincronizarConBeacon);
    }

    // --------------------------------------------------------------------- //
    // Arranque
    // --------------------------------------------------------------------- //

    /**
     * Decide qué hacer con lo que hay en el navegador según lo que diga el
     * servidor. El servidor manda siempre que la respuesta sea válida.
     */
    function aplicarProgreso(progreso) {
        if (!progreso) {
            // La sesión ha caducado o la API no ha respondido, así que no hay
            // forma de saber de qué cuenta es lo que hay en el navegador.
            //
            // Antes se seguía jugando con ello, y ahí estaba el problema: si
            // quien acaba de entrar es otro jugador, se le enseñaba la partida
            // del anterior. Ahora se descarta. No se pierde nada, porque la
            // copia buena está en el servidor y vuelve al recargar.
            log('Sin respuesta del servidor: no se sabe de quién es la partida.');
            vaciarGuardadosLocales();
            if (sesionValida) {
                detenerSincronizacion('error', {
                    mensaje: texto('error_cargar_recarga', 'No se ha podido cargar tu partida. Recarga la página.'),
                });
            }
            return;
        }

        var archivos = progreso.archivos || [];
        var version = progreso.version || 0;
        var propietarioPrevio = leerAlmacen(CLAVE_PROPIETARIO);

        var usuario = null;
        if (progreso.usuario_id !== undefined && progreso.usuario_id !== null) {
            usuario = String(progreso.usuario_id);
        }

        if (!usuario) {
            // El servidor no ha dicho de quién es la partida: mismo caso que
            // el de arriba, y se trata igual.
            log('El servidor no ha identificado la cuenta: se descarta lo local.');
            vaciarGuardadosLocales();
            detenerSincronizacion('error', {
                mensaje: texto('error_cargar_recarga', 'No se ha podido cargar tu partida. Recarga la página.'),
            });
            return;
        }

        // A partir de aquí, esta pestaña sólo guardará en esta cuenta, pase lo
        // que pase con la sesión del navegador mientras siga abierta.
        usuarioSesion = usuario;

        // ¿Consta que los guardados que hay en el navegador son de esta misma
        // cuenta?
        //
        // Sólo se dan por buenos si el propietario anotado coincide. Cualquier
        // otra situación se trata como "no son míos" y se borran: que haya
        // jugado otra cuenta, que no haya anotación porque los ficheros sean
        // anteriores a este control, o que no se pueda leer el almacén.
        //
        // Es deliberado que falle de este lado. Quedarse con unos guardados
        // ajenos mezcla las partidas de dos jugadores; borrarlos, como mucho,
        // obliga a rehacer un tramo que el servidor no llegó a recibir.
        var sonDeEstaCuenta = Boolean(usuario) &&
                              Boolean(propietarioPrevio) &&
                              propietarioPrevio === propietarioActual(usuario);

        if (!sonDeEstaCuenta) {
            if (propietarioPrevio && usuario) {
                log('El navegador tenía guardados de la cuenta', propietarioPrevio,
                    'y ahora entra la', usuario + ': se descartan.');
            } else {
                log('No consta de qué cuenta son los guardados del navegador:',
                    'se descartan y manda el servidor.');
            }
            vaciarGuardadosLocales();
        }

        if (usuario) {
            escribirAlmacen(CLAVE_PROPIETARIO, propietarioActual(usuario));
        }

        if (archivos.length) {
            var escritos = restaurarInstantanea(archivos);
            // Mismo orden de claves que en construirInstantanea(), o la huella
            // no coincidiría y se re-subiría lo que se acaba de descargar.
            ultimaHuella = huella(JSON.stringify({
                formato: 1,
                usuario_id: usuarioSesion,
                archivos: archivos,
            }));
            log('Progreso restaurado desde el servidor:', escritos, 'fichero(s).');
            avisarPagina('restaurado', {
                archivos: escritos,
                version: version,
                cuando: progreso.ultima_actualizacion,
            });
            return;
        }

        if (version > 0) {
            // La cuenta tuvo progreso y se reinició: hay que limpiar el
            // navegador para que la historia empiece de verdad desde cero.
            vaciarGuardadosLocales();
            log('La cuenta no tiene progreso (reiniciado): empezando de cero.');
        } else {
            // Cuenta nueva. Si a estas alturas queda algo en el navegador, es
            // que consta que era de esta misma cuenta (si no, se habría
            // borrado arriba): sería progreso que no llegó a subirse, así que
            // se respeta y la vigilancia lo subirá enseguida.
            log('Cuenta sin progreso en el servidor: partida nueva.');
        }
        avisarPagina('sin-progreso');
    }

    function engancharEmscripten(progreso) {
        window.Module = window.Module || {};

        var anterior = window.Module.onRuntimeInitialized;

        // onRuntimeInitialized se ejecuta cuando IDBFS ya está montado y
        // volcado desde IndexedDB, pero justo antes de que arranque main().
        // Es el único punto en el que se puede escribir en el directorio de
        // guardado sin que Ren'Py lo pise ni lo lea antes de tiempo.
        window.Module.onRuntimeInitialized = function () {
            try {
                aplicarProgreso(progreso);
            } catch (error) {
                console.error('[partida] Error restaurando el progreso:', error);
                avisarPagina('error', {
                    mensaje: texto('error_restaurar', 'No se ha podido restaurar tu partida.'),
                });
            }

            arrancarVigilancia();

            if (typeof anterior === 'function') {
                anterior();
            }
        };
    }

    /**
     * Carga el motor de Ren'Py reproduciendo el orden del index.html original:
     * renpy-pre.js primero y renpy.js después.
     *
     * El orden no es un detalle: renpy-pre.js es quien deja preparado
     * Module.preRun con el montaje de IDBFS. Si renpy.js se ejecutase antes,
     * se crearía su propio Module sin ese montaje y el juego no podría
     * guardar. Los <script> creados desde JavaScript son async por defecto y
     * no respetan el orden de inserción, así que hay que encadenarlos a mano.
     */
    function cargarMotor() {
        var pre = document.createElement('script');
        pre.async = false;
        pre.src = 'renpy-pre.js';

        pre.onload = function () {
            var principal = document.createElement('script');
            principal.async = true;
            principal.src = 'renpy.js';
            document.body.appendChild(principal);
        };

        pre.onerror = function () {
            console.error('[partida] No se ha podido cargar renpy-pre.js');
            avisarPagina('error', {
                mensaje: texto('error_juego', 'No se ha podido cargar el juego. Recarga la página.'),
            });
        };

        document.body.appendChild(pre);
    }

    avisarPagina('cargando');

    // Primero el progreso, después el motor: así el enganche a
    // onRuntimeInitialized ya tiene los ficheros en memoria y no hay carreras.
    descargarProgreso()
        .then(engancharEmscripten)
        .catch(function (error) {
            console.error('[partida] Fallo al preparar la sincronización:', error);
        })
        .then(cargarMotor);

    // --------------------------------------------------------------------- //
    // Capítulos
    // --------------------------------------------------------------------- //

    /**
     * La llama Ren'Py al terminar un capítulo (ver terminar_capitulo en
     * script.rpy). Apunta el capítulo en la cuenta y después lleva al jugador
     * a la sección de capítulos.
     *
     * La navegación va DESPUÉS de que el servidor conteste, no antes: si se
     * cambiase de página a mitad de la petición, el navegador la cancelaría y
     * el capítulo podría quedar sin marcar. Se vuelve igualmente aunque la
     * petición falle, para no dejar al jugador encallado en el juego.
     */
    window.marcarCapituloTerminado = function (numero) {

        function irALaSeccion() {
            try {
                window.parent.location.href = CONFIG.urlCapitulos;
            } catch (error) {
                log('No se ha podido volver a la sección de capítulos:', error);
            }
        }

        if (!sesionValida || !usuarioSesion) {
            log('Sin sesión válida: no se marca el capítulo', numero);
            irALaSeccion();
            return;
        }

        if (ES_LIBRE) {
            // Una repetición libre no es canon: terminarla NO marca el
            // capítulo ni mueve al jugador de sitio. Lo único que pasa es que
            // su guardado desaparece, para que la próxima vez empiece limpia.
            //
            // Esto es lo que evita el peor de los efectos: sin ello, releer
            // el capítulo 1 habría devuelto al jugador al capítulo 1 en su
            // progreso real, deshaciendo todo lo que llevaba avanzado.
            log('Repetición libre terminada: no se marca nada.');
            fetch(CONFIG.urlTerminarLibre, {
                method: 'POST',
                credentials: 'same-origin',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': obtenerCookie('csrftoken') || '',
                },
                body: JSON.stringify({ usuario_id: usuarioSesion }),
            }).catch(function (error) {
                log('No se ha podido cerrar la repetición libre:', error.message);
            }).then(irALaSeccion);
            return;
        }

        fetch(CONFIG.urlCompletarCapitulo, {
            method: 'POST',
            credentials: 'same-origin',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': obtenerCookie('csrftoken') || '',
            },
            body: JSON.stringify({
                usuario_id: usuarioSesion,
                capitulo: numero,
            }),
        }).then(function (respuesta) {
            log('Capitulo', numero, 'marcado ->', respuesta.status);
        }).catch(function (error) {
            log('No se ha podido marcar el capitulo', numero, error.message);
        }).then(irALaSeccion);
    };

    /**
     * La llama Ren'Py cuando el jugador pasa por una escena que desbloquea una
     * ficha de la biblioteca (ver descubrir en script.rpy).
     *
     * Es inofensivo llamarla de más: el servidor sólo la apunta una vez, y el
     * juego la vuelve a llamar cada vez que repite la escena. Si falla no pasa
     * nada grave: al terminar el capítulo, sus fichas cuentan como
     * descubiertas de todos modos (ver biblioteca.py).
     */
    window.descubrirEnBiblioteca = function (clave) {
        if (!sesionValida || !usuarioSesion) {
            log('Sin sesión válida: no se apunta la ficha', clave);
            return;
        }

        if (ES_LIBRE) {
            // Una repetición libre no es canon: lo que se vea en ella no
            // cuenta, igual que no cuenta terminarla.
            log('Repetición libre: no se apunta la ficha', clave);
            return;
        }

        fetch(CONFIG.urlDescubrir, {
            method: 'POST',
            credentials: 'same-origin',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': obtenerCookie('csrftoken') || '',
            },
            body: JSON.stringify({
                usuario_id: usuarioSesion,
                clave: clave,
            }),
        }).then(function (respuesta) {
            log('Ficha', clave, 'descubierta ->', respuesta.status);
        }).catch(function (error) {
            log('No se ha podido apuntar la ficha', clave, error.message);
        });
    };

    /**
     * Apunta una decisión del Love-o-metro (lo que aprecia un personaje).
     *
     * La llama Ren'Py con aprecio() (ver script.rpy) al elegir una respuesta.
     * Como descubrirEnBiblioteca: llamarla de más no suma dos veces (el
     * servidor guarda una por decisión) y en una relectura libre no se manda.
     */
    window.cambiarAprecio = function (personaje, decision, puntos) {
        if (!sesionValida || !usuarioSesion) {
            log('Sin sesión válida: no se apunta el aprecio', personaje, decision);
            return;
        }

        if (ES_LIBRE) {
            log('Repetición libre: no se apunta el aprecio', personaje, decision);
            return;
        }

        fetch(CONFIG.urlAprecio, {
            method: 'POST',
            credentials: 'same-origin',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': obtenerCookie('csrftoken') || '',
            },
            body: JSON.stringify({
                usuario_id: usuarioSesion,
                personaje: personaje,
                decision: decision,
                puntos: puntos,
            }),
        }).then(function (respuesta) {
            log('Aprecio', personaje, decision, puntos, '->', respuesta.status);
        }).catch(function (error) {
            log('No se ha podido apuntar el aprecio', decision, error.message);
        });
    };

    /**
     * Avisa al inventario de la cuenta de que se ha cogido o gastado un objeto.
     *
     * Las llama Ren'Py con coger() y gastar() (ver script.rpy), en la escena
     * en que pasa. Como descubrirEnBiblioteca: llamarlas de más es inofensivo
     * (el servidor sólo apunta cada cosa una vez) y en una repetición libre
     * no se manda nada, porque lo que pase en ella no cuenta.
     */
    function avisarInventario(url, clave, que) {
        if (!sesionValida || !usuarioSesion) {
            log('Sin sesión válida: no se apunta', que, clave);
            return;
        }

        if (ES_LIBRE) {
            log('Repetición libre: no se apunta', que, clave);
            return;
        }

        fetch(url, {
            method: 'POST',
            credentials: 'same-origin',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': obtenerCookie('csrftoken') || '',
            },
            body: JSON.stringify({
                usuario_id: usuarioSesion,
                objeto: clave,
            }),
        }).then(function (respuesta) {
            log('Objeto', clave, que, '->', respuesta.status);
        }).catch(function (error) {
            log('No se ha podido apuntar el objeto', clave, error.message);
        });
    }

    window.cogerObjeto = function (clave) {
        avisarInventario(CONFIG.urlCogerObjeto, clave, 'cogido');
    };

    window.gastarObjeto = function (clave) {
        avisarInventario(CONFIG.urlGastarObjeto, clave, 'gastado');
    };

    /**
     * Pide la compensación por haber tenido que rehacer un capítulo.
     *
     * La llama el juego desde guardado.rpy cuando descarta un guardado porque
     * el capítulo por el que iba ha cambiado. Aquí no se decide nada: quien
     * dice si corresponde, y cuántos PA son, es el servidor. Esta función se
     * limita a contarle lo que ha pasado.
     *
     * Por eso llamarla de más es inofensivo: el servidor sólo paga una vez por
     * capítulo y versión. Y hace falta que lo sea, porque el juego la llama
     * cada vez que arranca sin poder continuar, lo que puede ocurrir varias
     * veces seguidas mientras el jugador rehace el capítulo.
     */
    window.pedirBonificacionRehacer = function (numero, firma) {

        if (!sesionValida || !usuarioSesion) {
            log('Sin sesión válida: no se pide la bonificación.');
            return;
        }

        if (ES_LIBRE) {
            // Una relectura no cuenta para nada, tampoco para compensar: el
            // progreso de verdad sigue intacto en la partida principal.
            log('Repetición libre: no hay nada que compensar.');
            return;
        }

        fetch(CONFIG.urlBonificacionRehacer, {
            method: 'POST',
            credentials: 'same-origin',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': obtenerCookie('csrftoken') || '',
            },
            body: JSON.stringify({
                usuario_id: usuarioSesion,
                capitulo: (numero === undefined ? null : numero),
                firma: (firma === undefined ? null : firma),
            }),
        }).then(function (respuesta) {
            return respuesta.json();
        }).then(function (datos) {
            if (datos && datos.concedida) {
                log('Bonificación concedida: +' + datos.puntos + ' PA');
                // Las dos cosas viven en la página de fuera: el contador de la
                // cabecera y el cartel que explica lo que ha pasado.
                try {
                    if (window.parent && window.parent.actualizarPA) {
                        window.parent.actualizarPA(datos.saldo);
                    }
                    if (window.parent && window.parent.mostrarAvisoBonificacion) {
                        // Sacarlo ya, sin esperar a que cambie de página. Si
                        // esta llamada no llegase, el cartel saldría igual en
                        // la siguiente página: el servidor lo tiene apuntado
                        // como pendiente hasta que se cierra.
                        window.parent.mostrarAvisoBonificacion({
                            id: datos.aviso_id,
                            puntos: datos.puntos,
                            capitulo: datos.capitulo,
                            titulo_capitulo: datos.titulo_capitulo || ''
                        });
                    }
                } catch (error) {
                    log('No se ha podido avisar a la página:', error);
                }
            } else {
                log('Bonificación ya concedida antes: no se repite.');
            }
        }).catch(function (error) {
            log('No se ha podido pedir la bonificación:', error.message);
        });
    };

    /**
     * Le pasa a la web la version que tiene ahora mismo cada capitulo.
     *
     * La llama el juego al arrancar, una sola vez. El servidor compara cada
     * una con la que el jugador vio cuando termino ese capitulo y decide si
     * hay algo que avisarle; aqui no se decide nada.
     *
     * En una relectura no se manda: una relectura no cambia el progreso de
     * nadie y el aviso ya habra salido, o saldra, por la partida de verdad.
     */
    window.reportarFirmasDeCapitulos = function (firmas) {

        if (!sesionValida || !usuarioSesion || ES_LIBRE) {
            return;
        }

        fetch(CONFIG.urlFirmasCapitulos, {
            method: 'POST',
            credentials: 'same-origin',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': obtenerCookie('csrftoken') || '',
            },
            body: JSON.stringify({
                usuario_id: usuarioSesion,
                firmas: firmas || {},
            }),
        }).then(function (respuesta) {
            return respuesta.json();
        }).then(function (datos) {
            if (datos && datos.avisos && datos.avisos.length) {
                log('Capitulos terminados que han cambiado:', datos.avisos);
            }
        }).catch(function (error) {
            log('No se han podido informar las firmas:', error.message);
        });
    };

    // Expuesto para depurar desde la consola del navegador.
    window.partidaSync = {
        config: CONFIG,
        estado: function () {
            return {
                sesionValida: sesionValida,
                archivos: listarSincronizables(),
                ultimaHuella: ultimaHuella,
            };
        },
        guardarYa: function () {
            ultimaHuella = null;
            sincronizarAhora();
        },
    };
})();
