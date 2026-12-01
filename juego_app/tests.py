"""Pruebas de la sincronización de la partida con la cuenta.

Lo que se comprueba aquí es que el progreso de un jugador no pueda acabar
dentro de la cuenta de otro. El caso real que motivó estas pruebas: dejar el
juego abierto en una pestaña, registrarse con otra cuenta en otra pestaña y
encontrarse la historia del jugador anterior ya empezada. La cookie de sesión
es única para todo el navegador, así que la pestaña vieja seguía guardando y
el servidor escribía esa partida en la cuenta recién creada.
"""

import base64
import datetime
import json
import os
import shutil
import tempfile

from unittest import mock

from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.http import UnreadablePostError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .biblioteca import entradas_de_categoria, resumen_de_biblioteca
from .capitulos import BLOQUEADO, capitulo_jugable, estado_de_capitulos
from .inventario import (entregar_objeto, inventario_de,
                        sincronizar_inventario, usar_objeto)
from .puntos_accion import PA_DIARIOS, establecer, gastar

PA_INICIALES = settings.PA_INICIALES
from .models import (AvisoCapituloCambiado, BonificacionRehacer, Capitulo,
                    CapituloCompletado, EntradaBiblioteca,
                    EntradaDescubierta, EtapaDescubierta, FirmaCapitulo,
                    Objeto, ObjetoDeUsuario, PartidaLibre,
                    PartidaUsuario, PuntosAccion)


def instantanea(usuario_id, contenido=b'partida de ejemplo'):
    """Una instantánea válida, firmada con la cuenta que dice ser su dueña."""
    return {
        'formato': 1,
        'usuario_id': usuario_id,
        'archivos': [
            {'zona': 'saves',
            'nombre': 'auto-1-LT1.save',
            'datos': base64.b64encode(contenido).decode('ascii')},
        ],
    }


class SincronizacionPartidaTests(TestCase):
    """Las pruebas guardan de verdad, así que necesitan su propio MEDIA_ROOT.

    Django crea una base de datos aparte para los tests, pero NO un directorio
    de medios aparte: sin esto, cada instantánea de prueba se escribiría en el
    'media/saves/<id>' real, donde los ids de los usuarios de prueba chocan con
    los de los jugadores de verdad.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.media_temporal = tempfile.mkdtemp(prefix='tfg-pruebas-media-')
        cls.media_aislado = override_settings(MEDIA_ROOT=cls.media_temporal)
        cls.media_aislado.enable()

    @classmethod
    def tearDownClass(cls):
        cls.media_aislado.disable()
        shutil.rmtree(cls.media_temporal, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.ana = User.objects.create_user('ana', password='clave-de-prueba')
        self.bruno = User.objects.create_user('bruno', password='clave-de-prueba')
        self.url_guardar = reverse('guardar_partida')
        self.url_cargar = reverse('cargar_partida')

    def guardar(self, datos):
        return self.client.post(self.url_guardar,
                                data=json.dumps(datos),
                                content_type='application/json')

    def test_guarda_la_partida_de_la_cuenta_que_la_envia(self):
        self.client.force_login(self.ana)

        respuesta = self.guardar(instantanea(self.ana.pk))

        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue(PartidaUsuario.objects.get(usuario=self.ana).tiene_progreso)

    def test_rechaza_una_partida_marcada_con_otra_cuenta(self):
        """El caso de la pestaña que se quedó abierta con la sesión anterior."""
        self.client.force_login(self.ana)
        self.assertEqual(self.guardar(instantanea(self.ana.pk)).status_code, 200)

        # Ana sigue jugando en su pestaña, pero el navegador ya ha entrado
        # como Bruno: su instantánea llega con la sesión de Bruno.
        self.client.force_login(self.bruno)
        respuesta = self.guardar(instantanea(self.ana.pk))

        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.json()['error'], 'cuenta_distinta')
        # A Bruno no se le crea ni la fila: el rechazo ocurre antes de tocar la
        # base de datos.
        self.assertFalse(
            PartidaUsuario.objects.filter(usuario=self.bruno).exists()
        )

    def test_rechaza_una_partida_sin_dueño_declarado(self):
        self.client.force_login(self.ana)

        respuesta = self.guardar({'formato': 1, 'archivos': [
            {'zona': 'saves', 'nombre': 'auto-1-LT1.save',
            'datos': base64.b64encode(b'x').decode('ascii')},
        ]})

        self.assertEqual(respuesta.status_code, 409)
        self.assertFalse(PartidaUsuario.objects.filter(
            usuario=self.ana, num_archivos__gt=0).exists())

    def test_la_cuenta_nueva_empieza_sin_partida(self):
        """Lo que veía el jugador: la cuenta nueva no hereda nada."""
        self.client.force_login(self.ana)
        self.guardar(instantanea(self.ana.pk))

        self.client.force_login(self.bruno)
        self.guardar(instantanea(self.ana.pk))   # la pestaña vieja insiste

        respuesta = self.client.get(self.url_cargar)

        self.assertEqual(respuesta.status_code, 200)
        cuerpo = respuesta.json()
        self.assertEqual(cuerpo['archivos'], [])
        self.assertFalse(cuerpo['tiene_progreso'])
        self.assertEqual(cuerpo['usuario_id'], self.bruno.pk)

    def test_la_partida_de_cada_cuenta_no_se_pisa(self):
        self.client.force_login(self.ana)
        self.guardar(instantanea(self.ana.pk, b'la partida de Ana'))

        self.client.force_login(self.bruno)
        self.guardar(instantanea(self.bruno.pk, b'la partida de Bruno'))

        self.client.force_login(self.ana)
        archivos = self.client.get(self.url_cargar).json()['archivos']

        self.assertEqual(base64.b64decode(archivos[0]['datos']),
                        b'la partida de Ana')

    def test_un_multipart_truncado_se_rechaza_con_400(self):
        """El navegador corta la subida al cambiar de página.

        Pasa al cerrar la pestaña y, sobre todo, al terminar un capítulo:
        la página navega a la sección de capítulos mientras puede haber un
        autoguardado en vuelo. Antes eso salía como un 500 con una página de
        error de 200 KB en el terminal.
        """
        self.client.force_login(self.ana)

        crlf = bytes([13, 10])
        cuerpo = (b'--xyz' + crlf
                + b'Content-Disposition: form-data; name="snapshot"'
                + crlf)

        respuesta = self.client.post(
            self.url_guardar,
            data=cuerpo,
            content_type='multipart/form-data; boundary=xyz',
        )

        self.assertEqual(respuesta.status_code, 400)

    def test_una_conexion_cortada_no_revienta_el_servidor(self):
        """Django lanza UnreadablePostError si el cuerpo no llega entero.

        Es lo que ocurre cuando el navegador cambia de página mientras sube un
        autoguardado, y desde que terminar un capítulo lleva a la sección de
        capítulos pasa a menudo. Sin capturarlo salía un 500.
        """
        self.client.force_login(self.ana)

        with mock.patch('juego_app.views._leer_snapshot_de_peticion',
                        side_effect=UnreadablePostError('conexion cortada')):
            respuesta = self.guardar(instantanea(self.ana.pk))

        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(respuesta.json()['error'], 'peticion_incompleta')

    def test_si_la_base_esta_ocupada_responde_503_y_no_500(self):
        """SQLite sólo deja escribir a uno a la vez.

        El juego sube una partida cada pocos cientos de milisegundos, así que
        dos peticiones pueden coincidir. La configuración de DATABASES hace
        que esperen turno, pero si aun así se agota el plazo la respuesta
        tiene que ser un 503 que el cliente reintenta, no un 500.
        """
        from django.db import OperationalError

        self.client.force_login(self.ana)

        with mock.patch('juego_app.views.transaction.atomic',
                        side_effect=OperationalError('database is locked')):
            respuesta = self.guardar(instantanea(self.ana.pk))

        self.assertEqual(respuesta.status_code, 503)
        self.assertEqual(respuesta.json()['error'], 'base_ocupada')

    def test_cargar_identifica_siempre_la_cuenta(self):
        """El cliente necesita el usuario_id para marcar sus subidas."""
        self.client.force_login(self.bruno)

        cuerpo = self.client.get(self.url_cargar).json()

        self.assertEqual(cuerpo['usuario_id'], self.bruno.pk)


    def test_guardar_muchas_veces_no_deja_ficheros_sueltos(self):
        """Cada cuenta tiene una instantánea: no deben acumularse copias.

        Si el nombre ya está ocupado, Django por defecto no sobrescribe:
        inventa otro (partida_A1b2C3.json). Como el modelo apunta a un único
        fichero, los demás quedaban huérfanos ocupando disco. Se vio en el
        media/ real, con varios sobrantes por cuenta.
        """
        self.client.force_login(self.ana)

        for i in range(6):
            respuesta = self.guardar(
                instantanea(self.ana.pk, b'partida numero %d' % i))
            self.assertEqual(respuesta.status_code, 200)

        carpeta = os.path.join(self.media_temporal, 'saves', str(self.ana.pk))

        self.assertEqual(sorted(os.listdir(carpeta)), ['partida.json'])

    def test_el_guardado_bueno_es_el_ultimo(self):
        """Sobrescribir de verdad, no sólo no dejar sobras."""
        self.client.force_login(self.ana)

        self.guardar(instantanea(self.ana.pk, b'la primera'))
        self.guardar(instantanea(self.ana.pk, b'la ultima'))

        archivos = self.client.get(self.url_cargar).json()['archivos']

        self.assertEqual(base64.b64decode(archivos[0]['datos']), b'la ultima')


class CapitulosTests(TestCase):
    """Pruebas de la sección de capítulos.

    Lo que se comprueba es que un jugador no pueda colarse en un capítulo que
    todavía no le toca, y que terminar uno quede apuntado en su cuenta y sólo
    en la suya.
    """

    def setUp(self):
        # La migración de datos ya deja capítulos creados. Las pruebas montan
        # los suyos para no depender de ellos.
        #
        # Hay que vaciar primero lo que cuelga de ellos: desde que las fichas
        # y los objetos usan PROTECT, borrar un capítulo a secas falla. Y eso
        # es lo que se busca: obliga a decir en voz alta que también se quiere
        # tirar lo que depende, en vez de llevárselo por delante sin enterarse.
        ObjetoDeUsuario.objects.all().delete()
        Objeto.objects.all().delete()
        EntradaBiblioteca.objects.all().delete()
        Capitulo.objects.all().delete()

        self.ana = User.objects.create_user('ana', password='clave-de-prueba')
        self.bruno = User.objects.create_user('bruno', password='clave-de-prueba')

        self.uno = Capitulo.objects.create(
            numero=1, titulo='El despertar',
            etiqueta_renpy='capitulo_1', publicado=True)
        self.dos = Capitulo.objects.create(
            numero=2, titulo='La biblioteca',
            etiqueta_renpy='capitulo_2', publicado=True)
        self.tres = Capitulo.objects.create(
            numero=3, titulo='Por decidir',
            etiqueta_renpy='capitulo_3', publicado=False)

        self.url_completar = reverse('completar_capitulo')

    def estados(self, usuario):
        return {f['numero']: f['estado'] for f in estado_de_capitulos(usuario)}

    def completar(self, datos):
        return self.client.post(self.url_completar,
                                data=json.dumps(datos),
                                content_type='application/json')

    # -- estados --------------------------------------------------------- #

    def test_cuenta_nueva_solo_puede_empezar_el_primero(self):
        estados = self.estados(self.ana)

        self.assertEqual(estados[1], 'empezar')
        self.assertEqual(estados[2], 'bloqueado')
        self.assertEqual(estados[3], 'proximamente')

    def test_al_terminar_el_primero_se_desbloquea_el_segundo(self):
        CapituloCompletado.objects.create(usuario=self.ana, capitulo=self.uno)

        estados = self.estados(self.ana)

        self.assertEqual(estados[1], 'repetir')
        self.assertEqual(estados[2], 'empezar')
        self.assertEqual(estados[3], 'proximamente')

    def test_el_progreso_de_una_cuenta_no_afecta_a_otra(self):
        CapituloCompletado.objects.create(usuario=self.ana, capitulo=self.uno)

        self.assertEqual(self.estados(self.bruno)[1], 'empezar')
        self.assertEqual(self.estados(self.bruno)[2], 'bloqueado')

    def test_solo_avisa_de_sobrescritura_al_repetir(self):
        CapituloCompletado.objects.create(usuario=self.ana, capitulo=self.uno)

        avisos = {f['numero']: f['avisa_sobrescritura']
                for f in estado_de_capitulos(self.ana)}

        self.assertTrue(avisos[1])
        self.assertFalse(avisos[2])
        self.assertFalse(avisos[3])

    def test_lo_que_queda_por_detras_sale_palido_y_dice_repetir(self):
        """Terminados el 1 y el 2, el jugador está en el 2.

        El 1 queda por detrás: se ve pálido, pero sigue ofreciendo repetirlo.
        """
        self.client.force_login(self.ana)
        self.completar({'usuario_id': self.ana.pk, 'capitulo': 1})
        self.completar({'usuario_id': self.ana.pk, 'capitulo': 2})

        filas = {f['numero']: f for f in estado_de_capitulos(self.ana)}

        self.assertEqual(filas[1]['estado'], 'jugado')
        self.assertEqual(filas[1]['texto_boton'], 'Repetir capítulo')
        self.assertTrue(filas[1]['atenuado'])
        self.assertTrue(filas[1]['jugable'])
        self.assertTrue(filas[1]['avisa_sobrescritura'])

        self.assertEqual(filas[2]['estado'], 'repetir')
        self.assertEqual(filas[2]['texto_boton'], 'Repetir capítulo')
        self.assertFalse(filas[2]['atenuado'])

    def test_lo_que_queda_por_delante_vuelve_a_empezar_aunque_este_jugado(self):
        """Terminados el 1 y el 2, el jugador rehace el 1 y vuelve atrás.

        Ahora está en el 1, así que el 2 le queda por delante: se ofrece como
        el siguiente paso normal, sin palidecer, aunque ya lo jugara.
        """
        self.client.force_login(self.ana)
        self.completar({'usuario_id': self.ana.pk, 'capitulo': 1})
        self.completar({'usuario_id': self.ana.pk, 'capitulo': 2})

        self.completar({'usuario_id': self.ana.pk, 'capitulo': 1})

        filas = {f['numero']: f for f in estado_de_capitulos(self.ana)}

        self.assertEqual(filas[1]['estado'], 'repetir')
        self.assertFalse(filas[1]['atenuado'])

        self.assertEqual(filas[2]['estado'], 'empezar')
        self.assertEqual(filas[2]['texto_boton'], 'Empezar capítulo')
        self.assertFalse(filas[2]['atenuado'])
        self.assertFalse(filas[2]['avisa_sobrescritura'])

    def test_repetir_un_capitulo_bloquea_los_siguientes(self):
        """Mientras se repite el 1, el 2 se cierra hasta terminar aquel.

        La partida guardada es una sola. Si desde una repetición a medias se
        pudiera saltar al capítulo siguiente, lo que quedara de esa repetición
        se perdería sin avisar. Cerrando lo de delante, el jugador termina lo
        que empezó o vuelve atrás a propósito.
        """
        self.client.force_login(self.ana)
        self.completar({'usuario_id': self.ana.pk, 'capitulo': 1})
        self.completar({'usuario_id': self.ana.pk, 'capitulo': 2})

        # Pulsa "Repetir capítulo 1", pero todavía no lo ha terminado.
        self.client.get(reverse('inicio_juego'), {'capitulo': '1'})

        filas = {f['numero']: f for f in estado_de_capitulos(self.ana)}

        self.assertEqual(filas[1]['estado'], 'repetir')
        self.assertEqual(filas[2]['estado'], 'bloqueado')
        self.assertFalse(filas[2]['jugable'])
        self.assertTrue(filas[2]['bloqueado_por_repeticion'])

    def test_no_se_puede_colar_en_un_capitulo_cerrado_por_la_repeticion(self):
        """El cierre no es sólo visual: tampoco vale escribirlo en la URL."""
        self.client.force_login(self.ana)
        self.completar({'usuario_id': self.ana.pk, 'capitulo': 1})
        self.completar({'usuario_id': self.ana.pk, 'capitulo': 2})
        self.client.get(reverse('inicio_juego'), {'capitulo': '1'})

        self.assertIsNone(capitulo_jugable(self.ana, '2'))

    def test_al_terminar_la_repeticion_se_vuelven_a_abrir(self):
        self.client.force_login(self.ana)
        self.completar({'usuario_id': self.ana.pk, 'capitulo': 1})
        self.completar({'usuario_id': self.ana.pk, 'capitulo': 2})
        self.client.get(reverse('inicio_juego'), {'capitulo': '1'})

        # Termina la repetición.
        self.completar({'usuario_id': self.ana.pk, 'capitulo': 1})

        filas = {f['numero']: f for f in estado_de_capitulos(self.ana)}

        self.assertEqual(filas[2]['estado'], 'empezar')
        self.assertTrue(filas[2]['jugable'])

    def test_empezar_un_capitulo_nuevo_no_bloquea_nada_raro(self):
        """La marcha normal hacia delante no cambia.

        Con el 1 terminado y el 2 empezado, el 2 sigue siendo el sitio del
        jugador: el bloqueo sólo mira lo que viene DESPUÉS de donde está.
        """
        self.client.force_login(self.ana)
        self.completar({'usuario_id': self.ana.pk, 'capitulo': 1})
        self.client.get(reverse('inicio_juego'), {'capitulo': '2'})

        filas = {f['numero']: f for f in estado_de_capitulos(self.ana)}

        self.assertEqual(filas[1]['estado'], 'jugado')
        self.assertTrue(filas[1]['jugable'])
        # 'empezar' y no 'repetir': el 2 se está jugando por primera vez, no
        # consta como completado todavía.
        self.assertEqual(filas[2]['estado'], 'empezar')

    def test_jugar_lleva_a_capitulos_si_ya_termino_el_suyo(self):
        self.client.force_login(self.ana)
        self.completar({'usuario_id': self.ana.pk, 'capitulo': 1})

        respuesta = self.client.get(reverse('inicio_juego'))

        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(respuesta.url, reverse('capitulos'))

    def test_jugar_retoma_un_capitulo_a_medias_ya_completado_antes(self):
        """El jugador repite el capítulo 1 y se va a la lista a mirar algo.

        Al pulsar "Jugar" tiene que volver a su partida a medias. Antes le
        rebotaba a la lista, porque el capítulo constaba como completado de
        la vez anterior y se daba por hecho que no había nada que continuar.
        """
        self.client.force_login(self.ana)
        self.completar({'usuario_id': self.ana.pk, 'capitulo': 1})

        # Pulsa "Repetir capítulo 1" y lo deja a medias.
        self.client.get(reverse('inicio_juego'), {'capitulo': '1'})

        respuesta = self.client.get(reverse('inicio_juego'))

        self.assertEqual(respuesta.status_code, 200)

    def test_jugar_vuelve_a_llevar_a_la_lista_al_terminar_la_repeticion(self):
        """Y cuando acaba esa repetición, sí debe llevar a la lista."""
        self.client.force_login(self.ana)
        self.completar({'usuario_id': self.ana.pk, 'capitulo': 1})
        self.client.get(reverse('inicio_juego'), {'capitulo': '1'})

        self.completar({'usuario_id': self.ana.pk, 'capitulo': 1})

        respuesta = self.client.get(reverse('inicio_juego'))

        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(respuesta.url, reverse('capitulos'))

    def test_jugar_no_redirige_a_quien_esta_a_medias(self):
        self.client.force_login(self.ana)

        # Cuenta nueva: no ha terminado nada, tiene que entrar al juego.
        self.assertEqual(
            self.client.get(reverse('inicio_juego')).status_code, 200)

        # Empieza el capítulo 1 y lo deja a medias: sigue habiendo partida.
        self.client.get(reverse('inicio_juego'), {'capitulo': '1'})
        self.assertEqual(
            self.client.get(reverse('inicio_juego')).status_code, 200)

    # -- título encima del juego ----------------------------------------- #

    def test_el_titulo_del_juego_es_el_capitulo_que_se_juega(self):
        self.client.force_login(self.ana)

        respuesta = self.client.get(reverse('inicio_juego'), {'capitulo': '1'},
                                    follow=True)

        self.assertContains(
            respuesta, '<h2 class="titulo-juego">Capítulo 1: El despertar</h2>',
            html=True)

    def test_al_continuar_el_titulo_sigue_siendo_el_capitulo_a_medias(self):
        """Al pulsar "Jugar" no llega número por la URL: sale de la partida."""
        self.client.force_login(self.ana)
        self.completar({'usuario_id': self.ana.pk, 'capitulo': 1})
        self.client.get(reverse('inicio_juego'), {'capitulo': '2'})

        respuesta = self.client.get(reverse('inicio_juego'))

        self.assertContains(
            respuesta, '<h2 class="titulo-juego">Capítulo 2: La biblioteca</h2>',
            html=True)

    def test_la_pagina_del_juego_tiene_los_ajustes_de_musica(self):
        """Engranaje con barra de volumen y botón de silencio.

        Empiezan desactivados: sólo se activan cuando el juego ha arrancado
        y ha devuelto el volumen guardado en la cuenta.
        """
        self.client.force_login(self.ana)

        respuesta = self.client.get(reverse('inicio_juego'), {'capitulo': '1'},
                                    follow=True)

        self.assertContains(respuesta, 'id="ajustes-boton"')
        self.assertContains(
            respuesta,
            '<input type="range" id="volumen-musica" class="ajustes-barra" '
            'min="0" max="100" step="1" value="100" disabled>',
            html=True)
        self.assertContains(respuesta, 'id="silenciar-musica"')

    def test_una_cuenta_sin_capitulo_empezado_ve_tu_aventura(self):
        self.client.force_login(self.ana)

        respuesta = self.client.get(reverse('inicio_juego'))

        self.assertContains(
            respuesta, '<h2 class="titulo-juego">Tu aventura</h2>', html=True)

    # -- validación de lo que llega por la URL --------------------------- #

    def test_no_se_puede_colar_un_capitulo_bloqueado(self):
        self.assertIsNone(capitulo_jugable(self.ana, '2'))
        self.assertIsNone(capitulo_jugable(self.ana, '3'))
        self.assertIsNone(capitulo_jugable(self.ana, '99'))
        self.assertIsNone(capitulo_jugable(self.ana, 'hola'))
        self.assertIsNone(capitulo_jugable(self.ana, None))

    def test_se_acepta_el_capitulo_que_toca(self):
        self.assertEqual(capitulo_jugable(self.ana, '1'), 1)

    def test_la_pagina_del_juego_solo_pasa_capitulos_permitidos(self):
        self.client.force_login(self.ana)

        permitido = self.client.get(reverse('inicio_juego'), {'capitulo': '1'},
                                    follow=True)
        bloqueado = self.client.get(reverse('inicio_juego'), {'capitulo': '2'},
                                    follow=True)

        self.assertEqual(permitido.context['capitulo'], 1)
        self.assertIsNone(bloqueado.context['capitulo'])

    # -- marcar un capítulo como terminado -------------------------------- #

    def test_completar_marca_el_capitulo(self):
        self.client.force_login(self.ana)

        respuesta = self.completar({'usuario_id': self.ana.pk, 'capitulo': 1})

        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue(CapituloCompletado.objects.filter(
            usuario=self.ana, capitulo=self.uno).exists())

    def test_completar_dos_veces_no_duplica(self):
        self.client.force_login(self.ana)

        self.completar({'usuario_id': self.ana.pk, 'capitulo': 1})
        self.completar({'usuario_id': self.ana.pk, 'capitulo': 1})

        self.assertEqual(CapituloCompletado.objects.filter(
            usuario=self.ana).count(), 1)

    def test_completar_con_marca_de_otra_cuenta_devuelve_409(self):
        """La pestaña vieja abierta con la sesión anterior."""
        self.client.force_login(self.bruno)

        respuesta = self.completar({'usuario_id': self.ana.pk, 'capitulo': 1})

        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.json()['error'], 'cuenta_distinta')
        self.assertFalse(CapituloCompletado.objects.exists())

    def test_no_se_puede_completar_un_capitulo_sin_publicar(self):
        self.client.force_login(self.ana)

        respuesta = self.completar({'usuario_id': self.ana.pk, 'capitulo': 3})

        self.assertEqual(respuesta.status_code, 400)
        self.assertFalse(CapituloCompletado.objects.exists())

    def test_completar_sin_sesion_devuelve_401(self):
        respuesta = self.completar({'usuario_id': self.ana.pk, 'capitulo': 1})

        self.assertEqual(respuesta.status_code, 401)

    # -- la página -------------------------------------------------------- #

    def test_la_seccion_pide_iniciar_sesion(self):
        respuesta = self.client.get(reverse('capitulos'))

        self.assertEqual(respuesta.status_code, 302)
        self.assertIn('/la-botica/login/', respuesta.url)

    def test_la_seccion_muestra_los_capitulos(self):
        self.client.force_login(self.ana)

        respuesta = self.client.get(reverse('capitulos'))

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'El despertar')
        self.assertContains(respuesta, 'Empezar capítulo')
        self.assertContains(respuesta, 'Próximamente')

    def test_la_tarjeta_del_ya_jugado_sale_apagada_en_el_html(self):
        """La clase la pone la plantilla: hay que verla en el HTML."""
        self.client.force_login(self.ana)
        self.completar({'usuario_id': self.ana.pk, 'capitulo': 1})
        self.completar({'usuario_id': self.ana.pk, 'capitulo': 2})

        html = self.client.get(reverse('capitulos')).content.decode('utf-8')

        self.assertIn('tarjeta-capitulo jugado', html)
        self.assertIn('Repetir capítulo', html)
        self.assertEqual(html.count('tarjeta-capitulo jugado'), 1)


class RequisitosContrasenaTests(TestCase):
    """La lista de requisitos de la contraseña que se marca en el registro.

    El orden de las respuestas es el de AUTH_PASSWORD_VALIDATORS: parecido al
    usuario, longitud mínima, contraseña común y sólo números.
    """

    def comprobar(self, contrasena, usuario='ana'):
        respuesta = self.client.post(
            reverse('comprobar_contrasena'),
            data=json.dumps({'usuario': usuario, 'contrasena': contrasena}),
            content_type='application/json')
        self.assertEqual(respuesta.status_code, 200)
        return respuesta.json()['cumple']

    def test_la_pagina_pinta_un_requisito_por_regla(self):
        respuesta = self.client.get(reverse('registro'))

        self.assertContains(respuesta, 'class="requisito"', count=4)
        self.assertContains(respuesta, 'al menos 8 caracteres')

    def test_una_buena_contrasena_lo_cumple_todo(self):
        self.assertEqual(self.comprobar('Lavanda-y-Salvia-7'),
                         [True, True, True, True])

    def test_demasiado_corta(self):
        parecido, largo, comun, numerica = self.comprobar('Gl3n!')
        self.assertFalse(largo)
        self.assertTrue(numerica)

    def test_solo_numeros(self):
        self.assertFalse(self.comprobar('8203946175')[3])

    def test_contrasena_comun(self):
        self.assertFalse(self.comprobar('password123')[2])

    def test_parecida_al_nombre_de_usuario(self):
        self.assertFalse(self.comprobar('cintamaga', usuario='cintamaga')[0])

    def test_sin_sesion_y_sin_guardar_nada(self):
        cuentas = User.objects.count()

        self.comprobar('Lavanda-y-Salvia-7', usuario='nueva')

        self.assertEqual(User.objects.count(), cuentas)

    def test_rechaza_contrasenas_enormes(self):
        respuesta = self.client.post(
            reverse('comprobar_contrasena'),
            data=json.dumps({'usuario': 'ana', 'contrasena': 'x' * 10000}),
            content_type='application/json')

        self.assertEqual(respuesta.status_code, 400)


class PortadaTests(TestCase):
    """La portada hace las veces de menú principal."""

    def setUp(self):
        self.ana = User.objects.create_user('ana', password='clave-de-prueba')
        self.url = reverse('portada')

    def test_las_paginas_cuelgan_de_la_botica(self):
        self.assertEqual(self.url, '/la-botica/inicio/')
        self.assertEqual(reverse('inicio_juego'), '/la-botica/jugar/')
        self.assertEqual(reverse('login'), '/la-botica/login/')
        self.assertEqual(reverse('registro'), '/la-botica/registro/')

    def test_la_raiz_lleva_a_la_portada(self):
        """Para que no fallen los enlaces de cuando la portada era la raíz."""
        for vieja in ('/', '/la-botica/'):
            respuesta = self.client.get(vieja)
            self.assertEqual(respuesta.status_code, 302)
            self.assertEqual(respuesta.url, self.url)

    def test_pide_iniciar_sesion(self):
        respuesta = self.client.get(self.url)

        self.assertEqual(respuesta.status_code, 302)
        self.assertIn('/la-botica/login/', respuesta.url)

    def test_cada_capitulo_lleva_su_cartel_en_el_banner(self):
        self.client.force_login(self.ana)

        html = self.client.get(self.url).content.decode('utf-8')

        for numero in (1, 2, 3):
            self.assertIn('img/carteles/cartel%d.jpg' % numero, html)

    def test_el_banner_cuenta_de_que_va_cada_capitulo(self):
        self.client.force_login(self.ana)

        respuesta = self.client.get(self.url)

        self.assertContains(
            respuesta, 'Llegas a la ciudad por primera vez. ¿Qué secretos habrá?')
        self.assertContains(
            respuesta, '¿Quién es ese extraño chico? ¿Y qué es lo que querrá?')

    def test_lleva_al_juego_y_a_los_capitulos(self):
        self.client.force_login(self.ana)

        respuesta = self.client.get(self.url)

        self.assertContains(respuesta, 'href="%s"' % reverse('inicio_juego'))
        self.assertContains(respuesta, 'href="%s"' % reverse('capitulos'))

class InventarioYBibliotecaTests(TestCase):
    """Qué pasa con lo coleccionado al jugar y al repetir un capítulo.

    Con los objetos de verdad del capítulo 1 (0040_hatillo_y_llave):

    - El hatillo es por capítulo: aparece al llegar al 1, y se gasta en la
      escena del arcón (gastar) o, si no, al terminar el 1.
    - La llave es de escena: sólo aparece cuando el guion llama a coger.

    Repetir un capítulo desde cero (inicio_juego con ?capitulo=N) devuelve el
    inventario a como estaba al empezarlo. Y aparte de eso, PROTECT sigue
    impidiendo que borrar el catálogo se lleve por delante lo de los jugadores.
    """

    def setUp(self):
        self.ana = User.objects.create_user('ana', password='clave-de-prueba')

        # Se usa el catálogo que dejan las migraciones, que es el mismo con el
        # que juega la gente: si algún día se toca, estas pruebas lo notan.
        self.uno = Capitulo.objects.get(numero=1)
        self.dos = Capitulo.objects.get(numero=2)

        self.partida, _ = PartidaUsuario.objects.get_or_create(usuario=self.ana)

    def jugar(self, numero):
        """Deja la cuenta como si estuviera jugando ese capítulo."""
        self.partida.capitulo_actual = Capitulo.objects.get(numero=numero)
        self.partida.capitulo_en_curso = True
        self.partida.save()

    def terminar(self, numero):
        CapituloCompletado.objects.get_or_create(
            usuario=self.ana, capitulo=Capitulo.objects.get(numero=numero))
        self.partida.capitulo_en_curso = False
        self.partida.save()

    def abrir_inventario(self):
        """Equivale a que el jugador abra la pagina del inventario.

        Importa hacerlo explicito: la entrega de objetos ocurre justo ahi, al
        consultarlo, no al terminar el capitulo. Sin esta llamada no se
        entrega nada y una prueba puede parecer que falla cuando lo que pasa
        es que nadie ha mirado todavia.
        """
        objetos, usados = inventario_de(self.ana)
        return ([o['clave'] for o in objetos], [o['clave'] for o in usados])

    def claves_sin_tocar_nada(self):
        """Lo que hay apuntado, SIN entregar lo que pudiera faltar."""
        objetos, usados = inventario_de(self.ana, sincronizar=False)
        return ([o['clave'] for o in objetos], [o['clave'] for o in usados])

    # -- la pregunta: repetir un capítulo ------------------------------- #

    def repetir(self, numero):
        """Pulsa "Repetir capítulo": la entrada al juego de verdad."""
        self.client.force_login(self.ana)
        self.client.get(reverse('inicio_juego'), {'capitulo': str(numero)})

    def jugar_el_capitulo_1_entero(self):
        """Lleva el hatillo, recibe la llave y guarda la ropa en el arcón."""
        self.jugar(1)
        entregar_objeto(self.ana, 'llave_arcon')
        usar_objeto(self.ana, 'hatillo')
        self.terminar(1)

    # -- el capítulo 1 ---------------------------------------------------- #

    def test_al_empezar_lleva_el_hatillo_y_no_la_llave(self):
        self.jugar(1)

        lleva, usados = self.abrir_inventario()

        self.assertEqual(lleva, ['hatillo'])
        self.assertEqual(usados, [])

    def test_la_llave_aparece_cuando_glen_la_da(self):
        self.jugar(1)

        entregar_objeto(self.ana, 'llave_arcon')

        lleva, _ = self.abrir_inventario()
        self.assertEqual(sorted(lleva), ['hatillo', 'llave_arcon'])

    def test_el_hatillo_se_gasta_aunque_no_se_haya_mirado_el_inventario(self):
        """El juego lo gasta en el arcón sin que nadie haya abierto la página."""
        self.jugar(1)

        fila, usado_ahora = usar_objeto(self.ana, 'hatillo')

        self.assertTrue(usado_ahora)
        self.assertTrue(fila.usado)

    def test_al_terminar_el_capitulo_la_llave_sigue_y_el_hatillo_en_gris(self):
        self.jugar_el_capitulo_1_entero()

        lleva, usados = self.abrir_inventario()

        self.assertEqual(lleva, ['llave_arcon'])
        self.assertEqual(usados, ['hatillo'])

    # -- repetir un capítulo ---------------------------------------------- #

    def test_repetir_el_capitulo_devuelve_el_inventario_a_su_inicio(self):
        self.jugar_el_capitulo_1_entero()

        self.repetir(1)

        lleva, usados = self.abrir_inventario()
        self.assertEqual(lleva, ['hatillo'])
        self.assertEqual(usados, [])

    def test_repetir_un_capitulo_posterior_no_toca_lo_del_anterior(self):
        self.jugar_el_capitulo_1_entero()
        self.jugar(2)
        self.terminar(2)

        self.repetir(2)

        lleva, usados = self.abrir_inventario()
        self.assertEqual(lleva, ['llave_arcon'])
        self.assertEqual(usados, ['hatillo'])

    def test_repetir_un_capitulo_no_duplica_sus_objetos(self):
        for _ in range(4):        # lo rehace cuatro veces
            self.jugar_el_capitulo_1_entero()
            self.repetir(1)

        self.jugar_el_capitulo_1_entero()

        self.assertEqual(
            ObjetoDeUsuario.objects.filter(usuario=self.ana).count(),
            Objeto.objects.filter(capitulo_obtencion=self.uno).count(),
        )

    # -- la otra regla: un objeto perdido vuelve ------------------------ #

    def test_un_objeto_perdido_por_un_fallo_vuelve_al_recargar(self):
        self.jugar(1)
        self.abrir_inventario()              # se le entrega el hatillo

        ObjetoDeUsuario.objects.filter(
            usuario=self.ana, objeto__clave='hatillo').delete()
        # Mirando sin sincronizar se ve el hueco que dejó el fallo.
        self.assertNotIn('hatillo', self.claves_sin_tocar_nada()[0])

        sincronizar_inventario(self.ana)     # equivale a recargar la página

        self.assertIn('hatillo', self.claves_sin_tocar_nada()[0])

    # -- la protección del catálogo ------------------------------------- #

    def test_no_se_puede_borrar_un_capitulo_con_progreso_detras(self):
        """El fallo que costó las fichas y los objetos de la base real.

        Antes esto borraba en silencio los capítulos completados de TODAS las
        cuentas, las fichas de la biblioteca y el catálogo de objetos.
        """
        from django.db.models import ProtectedError

        self.jugar(1)
        self.terminar(1)
        # Lo que hay antes del intento, sea cual sea el catálogo del momento:
        # lo que importa es que no se pierda nada, no cuántas filas haya.
        fichas = EntradaBiblioteca.objects.count()
        objetos = Objeto.objects.count()

        with self.assertRaises(ProtectedError):
            Capitulo.objects.all().delete()

        self.assertEqual(Capitulo.objects.count(), 3)
        self.assertTrue(CapituloCompletado.objects.filter(usuario=self.ana).exists())
        self.assertEqual(EntradaBiblioteca.objects.count(), fichas)
        self.assertEqual(Objeto.objects.count(), objetos)

    def test_no_se_puede_borrar_un_objeto_que_alguien_lleva(self):
        from django.db.models import ProtectedError

        self.jugar(1)
        self.abrir_inventario()              # ahora sí lo lleva encima

        with self.assertRaises(ProtectedError):
            Objeto.objects.filter(clave='hatillo').delete()

        self.assertTrue(Objeto.objects.filter(clave='hatillo').exists())


class LugaresPorEscenaTests(TestCase):
    """Fichas de la biblioteca que se desbloquean en una escena concreta.

    Son los lugares del capítulo 1 (0032_lugares_del_capitulo_1): llevan clave
    y no salen al empezar el capítulo, sino cuando el guion llama a
    descubrir("<clave>") y la web lo apunta.
    """

    def setUp(self):
        self.ana = User.objects.create_user('ana', password='clave-de-prueba')
        self.bruno = User.objects.create_user('bruno', password='clave-de-prueba')
        self.uno = Capitulo.objects.get(numero=1)
        self.url = reverse('descubrir_en_biblioteca')

        partida, _ = PartidaUsuario.objects.get_or_create(usuario=self.ana)
        partida.capitulo_actual = self.uno
        partida.capitulo_en_curso = True
        partida.save()

    def lugares(self, usuario):
        descubiertas, _ = entradas_de_categoria(usuario, 'lugar')
        return [d['nombre'] for d in descubiertas]

    def descubrir(self, clave, usuario_id=None):
        return self.client.post(
            self.url,
            data=json.dumps({'usuario_id': usuario_id or self.ana.pk,
                             'clave': clave}),
            content_type='application/json')

    def test_los_cinco_lugares_del_capitulo_1_tienen_clave(self):
        claves = set(EntradaBiblioteca.objects
                     .filter(categoria='lugar', capitulo=self.uno)
                     .values_list('clave', flat=True))
        self.assertEqual(claves, {'campos_celnaria', 'celnaria',
                                  'barrio_principal', 'la_botica',
                                  'el_dormitorio'})

    def test_empezar_el_capitulo_no_destapa_los_lugares(self):
        """Antes bastaba con llegar al capítulo; con clave, no."""
        self.assertEqual(self.lugares(self.ana), [])

    def test_el_juego_destapa_el_lugar_de_la_escena(self):
        self.client.force_login(self.ana)

        respuesta = self.descubrir('campos_celnaria')

        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue(respuesta.json()['nueva'])
        self.assertEqual(self.lugares(self.ana), ['Los Campos de Celnaria'])

    def test_repetir_la_escena_no_duplica_ni_falla(self):
        self.client.force_login(self.ana)
        self.descubrir('celnaria')

        otra_vez = self.descubrir('celnaria')

        self.assertEqual(otra_vez.status_code, 200)
        self.assertFalse(otra_vez.json()['nueva'])
        self.assertEqual(EntradaDescubierta.objects.filter(usuario=self.ana)
                         .count(), 1)

    def test_lo_descubierto_es_de_cada_cuenta(self):
        self.client.force_login(self.ana)
        self.descubrir('la_botica')

        self.assertEqual(self.lugares(self.bruno), [])

    def test_terminar_el_capitulo_no_destapa_lo_no_visitado(self):
        """Sólo cuenta lo apuntado: si no, repetirlo no podría taparlo."""
        CapituloCompletado.objects.create(usuario=self.ana, capitulo=self.uno)

        self.assertEqual(self.lugares(self.ana), [])

    # -- repetir un capítulo desde cero ---------------------------------- #

    def preparar_dos_capitulos(self):
        """Ana ha terminado el 1 y el 2 y tiene un lugar descubierto en cada uno."""
        dos = Capitulo.objects.get(numero=2)
        EntradaBiblioteca.objects.create(
            categoria='lugar', nombre='Lugar de prueba del 2',
            descripcion='-', capitulo=dos, clave='prueba_cap_2', orden=99)
        CapituloCompletado.objects.create(usuario=self.ana, capitulo=self.uno)
        CapituloCompletado.objects.create(usuario=self.ana, capitulo=dos)
        # Terminó el 2 y no tiene nada a medias: todo está abierto.
        PartidaUsuario.objects.filter(usuario=self.ana).update(
            capitulo_actual=dos, capitulo_en_curso=False)

        self.client.force_login(self.ana)
        self.descubrir('celnaria')
        self.descubrir('prueba_cap_2')
        self.assertEqual(sorted(self.lugares(self.ana)),
                         ['Celnaria', 'Lugar de prueba del 2'])

    def test_repetir_un_capitulo_tapa_sus_lugares_y_los_siguientes(self):
        self.preparar_dos_capitulos()

        self.client.get(reverse('inicio_juego'), {'capitulo': '1'})

        self.assertEqual(self.lugares(self.ana), [])

    def test_repetir_un_capitulo_respeta_los_anteriores(self):
        self.preparar_dos_capitulos()

        self.client.get(reverse('inicio_juego'), {'capitulo': '2'})

        self.assertEqual(self.lugares(self.ana), ['Celnaria'])

    def test_al_repetir_se_vuelven_a_destapar_al_pasar(self):
        self.preparar_dos_capitulos()
        self.client.get(reverse('inicio_juego'), {'capitulo': '1'})

        self.descubrir('celnaria')

        self.assertEqual(self.lugares(self.ana), ['Celnaria'])

    def test_la_relectura_libre_no_tapa_nada(self):
        self.preparar_dos_capitulos()

        self.client.get(reverse('inicio_juego'),
                        {'capitulo': '1', 'modo': 'libre'})

        self.assertEqual(sorted(self.lugares(self.ana)),
                         ['Celnaria', 'Lugar de prueba del 2'])

    def test_clave_desconocida(self):
        self.client.force_login(self.ana)

        respuesta = self.descubrir('no_existe')

        self.assertEqual(respuesta.status_code, 404)
        self.assertEqual(respuesta.json()['error'], 'ficha_desconocida')

    def test_no_se_apunta_a_otra_cuenta(self):
        """Pestaña vieja con la sesión de otra cuenta: se rechaza."""
        self.client.force_login(self.ana)

        respuesta = self.descubrir('celnaria', usuario_id=self.bruno.pk)

        self.assertEqual(respuesta.status_code, 409)
        self.assertFalse(EntradaDescubierta.objects.exists())

    def test_sin_sesion(self):
        respuesta = self.descubrir('celnaria')

        self.assertEqual(respuesta.status_code, 401)


class PersonajesConEtapasTests(TestCase):
    """Fichas que cambian al avanzar la historia (EtapaEntrada).

    Son los personajes de 0035: Glen "parece que trabaja solo" hasta el
    capítulo 2, y el chico misterioso es "???" hasta que Glen lo presenta.
    """

    def setUp(self):
        self.ana = User.objects.create_user('ana', password='clave-de-prueba')
        self.uno = Capitulo.objects.get(numero=1)
        self.dos = Capitulo.objects.get(numero=2)
        # Ha terminado el 1 y está en el 2: todo abierto.
        CapituloCompletado.objects.create(usuario=self.ana, capitulo=self.uno)
        PartidaUsuario.objects.create(usuario=self.ana, capitulo_actual=self.dos,
                                      capitulo_en_curso=True)
        self.client.force_login(self.ana)

    def descubrir(self, clave):
        return self.client.post(
            reverse('descubrir_en_biblioteca'),
            data=json.dumps({'usuario_id': self.ana.pk, 'clave': clave}),
            content_type='application/json')

    # Una etapa puede cambiar el nombre de la ficha, así que se busca por
    # cualquiera de los nombres que puede tener.
    NOMBRES = {
        'cochero': ('El Cochero',),
        'tio_glen': ('Tío Glen',),
        'oliver': ('???', 'Oliver'),
    }

    def ficha(self, clave):
        """La ficha tal como la ve Ana, o None si no la tiene descubierta."""
        descubiertas, _ = entradas_de_categoria(self.ana, 'personaje')
        for ficha in descubiertas:
            if ficha['nombre'] in self.NOMBRES[clave]:
                return ficha
        return None

    def test_oliver_empieza_como_desconocido(self):
        self.descubrir('oliver')

        ficha = self.ficha('oliver')

        self.assertEqual(ficha['nombre'], '???')
        self.assertIn('chico misterioso', ficha['descripcion'])

    def test_al_presentarlo_cambia_su_nombre_y_su_ficha(self):
        self.descubrir('oliver')

        respuesta = self.descubrir('oliver_presentado')

        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue(respuesta.json()['nueva'])
        ficha = self.ficha('oliver')
        self.assertEqual(ficha['nombre'], 'Oliver')
        self.assertIn('ayudante del tío Glen', ficha['descripcion'])
        self.assertNotIn('chico misterioso', ficha['descripcion'])

    def test_glen_trabaja_solo_en_negrita_hasta_el_capitulo_2(self):
        self.descubrir('tio_glen')

        html = str(self.ficha('tio_glen')['descripcion_html'])

        self.assertIn('<strong>Parece que trabaja solo</strong>', html)

    def test_glen_cambia_la_frase_al_conocer_a_su_ayudante(self):
        self.descubrir('tio_glen')
        self.descubrir('glen_tiene_ayudante')

        ficha = self.ficha('tio_glen')

        self.assertNotIn('trabaja solo', ficha['descripcion'])
        self.assertIn('Glen tiene un ayudante llamado Oliver',
                      ficha['descripcion'])
        self.assertEqual(ficha['nombre'], 'Tío Glen')

    def test_repetir_el_capitulo_2_deshace_las_etapas_pero_no_las_fichas(self):
        self.descubrir('oliver')
        self.descubrir('oliver_presentado')

        self.client.get(reverse('inicio_juego'), {'capitulo': '2'})

        self.assertFalse(EtapaDescubierta.objects.filter(usuario=self.ana).exists())
        self.assertEqual(self.ficha('oliver')['nombre'], '???')

    def test_el_unico_archivo_es_la_carta_de_glen(self):
        archivos = EntradaBiblioteca.objects.filter(categoria='archivo')
        self.assertEqual(list(archivos.values_list('clave', flat=True)),
                         ['carta_glen'])

        self.descubrir('carta_glen')

        descubiertas, por_descubrir = entradas_de_categoria(self.ana, 'archivo')
        self.assertEqual([f['nombre'] for f in descubiertas],
                         ['Carta de Tío Glen'])
        self.assertEqual(por_descubrir, 0)

    def test_la_descripcion_no_deja_colar_html(self):
        ficha = EntradaBiblioteca.objects.get(clave='cochero')
        ficha.descripcion = '<script>alert(1)</script> **ojo**'
        ficha.save()
        self.descubrir('cochero')

        descubiertas, _ = entradas_de_categoria(self.ana, 'personaje')
        html = str([f for f in descubiertas
                    if f['nombre'] == 'El Cochero'][0]['descripcion_html'])

        self.assertNotIn('<script>', html)
        self.assertIn('&lt;script&gt;', html)
        self.assertIn('<strong>ojo</strong>', html)


class RepeticionLibreTests(TestCase):
    """Releer un capitulo sin que cuente para la partida.

    Lo que se protege aqui es una sola cosa, pero es la importante: la partida
    real del jugador no puede cambiar por haber releido un capitulo. Ni su
    fichero de guardado, ni por donde va, ni lo que tiene desbloqueado.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.media_temporal = tempfile.mkdtemp(prefix='tfg-libre-media-')
        cls.media_aislado = override_settings(MEDIA_ROOT=cls.media_temporal)
        cls.media_aislado.enable()

    @classmethod
    def tearDownClass(cls):
        cls.media_aislado.disable()
        shutil.rmtree(cls.media_temporal, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.ana = User.objects.create_user('ana', password='clave-de-prueba')
        self.client.force_login(self.ana)

        self.uno = Capitulo.objects.get(numero=1)
        self.dos = Capitulo.objects.get(numero=2)

        # Ana ha terminado los dos capitulos publicados.
        for capitulo in (self.uno, self.dos):
            CapituloCompletado.objects.create(usuario=self.ana, capitulo=capitulo)
        self.partida, _ = PartidaUsuario.objects.get_or_create(usuario=self.ana)
        self.partida.capitulo_actual = self.dos
        self.partida.capitulo_en_curso = False
        self.partida.save()

    def guardar(self, datos):
        return self.client.post(reverse('guardar_partida'),
                                data=json.dumps(datos),
                                content_type='application/json')

    def abrir_libre(self, numero):
        return self.client.get(reverse('inicio_juego'),
                               {'capitulo': numero, 'modo': 'libre'})

    # -- abrir la relectura --------------------------------------------- #

    def test_abrir_una_relectura_no_toca_la_partida(self):
        antes = (self.partida.capitulo_actual_id,
                 self.partida.capitulo_en_curso,
                 self.partida.version)

        self.abrir_libre(1)

        self.partida.refresh_from_db()
        despues = (self.partida.capitulo_actual_id,
                   self.partida.capitulo_en_curso,
                   self.partida.version)
        self.assertEqual(antes, despues)

    def test_solo_se_puede_releer_lo_ya_terminado(self):
        bruno = User.objects.create_user('bruno', password='clave-de-prueba')
        self.client.force_login(bruno)

        respuesta = self.client.get(reverse('inicio_juego'),
                                    {'capitulo': 1, 'modo': 'libre'})

        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(respuesta.url, reverse('capitulos'))
        self.assertFalse(PartidaLibre.objects.filter(usuario=bruno).exists())

    def test_abrir_la_relectura_de_otro_capitulo_sustituye_la_anterior(self):
        self.abrir_libre(1)
        self.guardar({'formato': 1, 'usuario_id': self.ana.pk, 'modo': 'libre',
                      'archivos': [{'zona': 'saves', 'nombre': 'auto-1.save',
                                    'datos': base64.b64encode(b'relectura del 1').decode('ascii')}]})
        self.assertTrue(PartidaLibre.objects.get(usuario=self.ana).tiene_progreso)

        self.abrir_libre(2)

        repeticion = PartidaLibre.objects.get(usuario=self.ana)
        self.assertEqual(repeticion.capitulo, self.dos)
        self.assertFalse(repeticion.tiene_progreso)
        self.assertEqual(PartidaLibre.objects.filter(usuario=self.ana).count(), 1)

    # -- los dos guardados, separados ----------------------------------- #

    def test_lo_guardado_en_la_relectura_no_entra_en_la_partida(self):
        self.guardar({'formato': 1, 'usuario_id': self.ana.pk,
                      'archivos': [{'zona': 'saves', 'nombre': 'auto-1.save',
                                    'datos': base64.b64encode(b'mi partida').decode('ascii')}]})
        self.abrir_libre(1)

        self.guardar({'formato': 1, 'usuario_id': self.ana.pk, 'modo': 'libre',
                      'archivos': [{'zona': 'saves', 'nombre': 'auto-1.save',
                                    'datos': base64.b64encode(b'una relectura').decode('ascii')}]})

        oficial = self.client.get(reverse('cargar_partida')).json()
        libre = self.client.get(reverse('cargar_partida'), {'modo': 'libre'}).json()

        self.assertEqual(base64.b64decode(oficial['archivos'][0]['datos']),
                         b'mi partida')
        self.assertEqual(base64.b64decode(libre['archivos'][0]['datos']),
                         b'una relectura')

    def test_son_ficheros_distintos_en_disco(self):
        self.guardar({'formato': 1, 'usuario_id': self.ana.pk,
                      'archivos': [{'zona': 'saves', 'nombre': 'a.save',
                                    'datos': base64.b64encode(b'x').decode('ascii')}]})
        self.abrir_libre(1)
        self.guardar({'formato': 1, 'usuario_id': self.ana.pk, 'modo': 'libre',
                      'archivos': [{'zona': 'saves', 'nombre': 'a.save',
                                    'datos': base64.b64encode(b'y').decode('ascii')}]})

        carpeta = os.path.join(self.media_temporal, 'saves', str(self.ana.pk))

        self.assertEqual(sorted(os.listdir(carpeta)),
                         ['libre.json', 'partida.json'])

    def test_guardar_en_libre_sin_relectura_abierta_se_rechaza(self):
        """Pasa si se descarta la relectura con el juego abierto."""
        respuesta = self.guardar(
            {'formato': 1, 'usuario_id': self.ana.pk, 'modo': 'libre',
             'archivos': [{'zona': 'saves', 'nombre': 'a.save',
                           'datos': base64.b64encode(b'x').decode('ascii')}]})

        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.json()['error'], 'sin_repeticion_libre')
        # Y lo que importa: no se ha colado en la partida real.
        self.assertFalse(
            PartidaUsuario.objects.get(usuario=self.ana).tiene_progreso)

    def test_un_modo_desconocido_escribe_en_la_partida_normal(self):
        """Ante un valor raro, lo seguro es la partida de siempre."""
        self.guardar({'formato': 1, 'usuario_id': self.ana.pk, 'modo': 'inventado',
                      'archivos': [{'zona': 'saves', 'nombre': 'a.save',
                                    'datos': base64.b64encode(b'x').decode('ascii')}]})

        self.assertTrue(
            PartidaUsuario.objects.get(usuario=self.ana).tiene_progreso)
        self.assertFalse(PartidaLibre.objects.filter(usuario=self.ana).exists())

    # -- terminarla ------------------------------------------------------ #

    def test_terminar_la_relectura_no_mueve_el_progreso(self):
        self.abrir_libre(1)

        respuesta = self.client.post(
            reverse('terminar_repeticion_libre'),
            data=json.dumps({'usuario_id': self.ana.pk}),
            content_type='application/json')

        self.assertEqual(respuesta.status_code, 200)
        self.partida.refresh_from_db()
        # Sigue donde estaba: en el 2, no en el 1 que acaba de releer.
        self.assertEqual(self.partida.capitulo_actual, self.dos)
        self.assertFalse(PartidaLibre.objects.filter(usuario=self.ana).exists())

    def test_terminar_la_relectura_no_marca_capitulos(self):
        self.abrir_libre(1)
        antes = CapituloCompletado.objects.filter(usuario=self.ana).count()

        self.client.post(reverse('terminar_repeticion_libre'),
                         data=json.dumps({'usuario_id': self.ana.pk}),
                         content_type='application/json')

        self.assertEqual(
            CapituloCompletado.objects.filter(usuario=self.ana).count(), antes)

    def test_terminar_con_marca_de_otra_cuenta_se_rechaza(self):
        self.abrir_libre(1)

        respuesta = self.client.post(
            reverse('terminar_repeticion_libre'),
            data=json.dumps({'usuario_id': self.ana.pk + 999}),
            content_type='application/json')

        self.assertEqual(respuesta.status_code, 409)
        self.assertTrue(PartidaLibre.objects.filter(usuario=self.ana).exists())

    def test_descartarla_desde_la_web(self):
        self.abrir_libre(1)

        respuesta = self.client.post(reverse('descartar_repeticion_libre'))

        self.assertEqual(respuesta.status_code, 302)
        self.assertFalse(PartidaLibre.objects.filter(usuario=self.ana).exists())
        self.partida.refresh_from_db()
        self.assertEqual(self.partida.capitulo_actual, self.dos)

    def test_descartar_solo_por_post(self):
        self.abrir_libre(1)

        respuesta = self.client.get(reverse('descartar_repeticion_libre'))

        self.assertEqual(respuesta.status_code, 405)
        self.assertTrue(PartidaLibre.objects.filter(usuario=self.ana).exists())

    # -- la seccion de capitulos ----------------------------------------- #

    def test_la_seccion_ofrece_releer_lo_terminado(self):
        html = self.client.get(reverse('capitulos')).content.decode('utf-8')

        self.assertIn('modo=libre', html)
        self.assertIn('Releer capítulo (Sin PAs)', html)

    def test_la_relectura_no_cierra_los_capitulos_siguientes(self):
        """La diferencia con la repetición oficial, en una línea.

        Repetir el 1 de forma oficial cierra el 2 hasta terminarlo. Releerlo
        no cierra nada: para eso existe.
        """
        from .capitulos import estado_de_capitulos

        self.abrir_libre(1)

        filas = {f['numero']: f for f in estado_de_capitulos(self.ana)}

        self.assertNotEqual(filas[2]['estado'], 'bloqueado')
        self.assertTrue(filas[2]['jugable'])

    def test_sin_boton_de_releer_en_un_capitulo_cerrado(self):
        """El boton salia pulsable y luego rebotaba a esta misma pagina.

        Mientras se repite el 1, el 2 esta cerrado. Ofrecer ahi "Releer
        capitulo" era enseñar algo que al pulsarlo no hacia nada y no explicaba
        por que.
        """
        from .capitulos import estado_de_capitulos

        # Empieza a repetir el capitulo 1 de forma oficial.
        self.client.get(reverse('inicio_juego'), {'capitulo': 1})

        filas = {f['numero']: f for f in estado_de_capitulos(self.ana)}

        self.assertEqual(filas[2]['estado'], 'bloqueado')
        self.assertFalse(filas[2]['permite_libre'])
        # Y el 1, que es el que se esta repitiendo, si lo permite.
        self.assertTrue(filas[1]['permite_libre'])

    def test_el_boton_desaparece_de_la_pagina(self):
        self.client.get(reverse('inicio_juego'), {'capitulo': 1})

        html = self.client.get(reverse('capitulos')).content.decode('utf-8')

        # Se cuentan los botones de verdad, no el texto.
        self.assertEqual(html.count('class="boton-libre'), 1)

    def test_una_relectura_abierta_queda_en_pausa_si_su_capitulo_se_cierra(self):
        """Con una relectura del 2 abierta, repetir el 1 la deja en pausa."""
        self.abrir_libre(2)
        self.client.get(reverse('inicio_juego'), {'capitulo': 1})

        html = self.client.get(reverse('capitulos')).content.decode('utf-8')

        self.assertIn('En pausa mientras repites otro capítulo', html)
        self.assertNotIn('Continuar relectura', html)
        # Pero no se pierde: sigue guardada y se puede descartar.
        self.assertTrue(PartidaLibre.objects.filter(usuario=self.ana).exists())
        self.assertIn('Descartar', html)

    def test_al_terminar_la_repeticion_vuelve_a_poderse_retomar(self):
        self.abrir_libre(2)
        self.client.get(reverse('inicio_juego'), {'capitulo': 1})
        self.client.post(reverse('completar_capitulo'),
                         data=json.dumps({'usuario_id': self.ana.pk,
                                          'capitulo': 1}),
                         content_type='application/json')

        html = self.client.get(reverse('capitulos')).content.decode('utf-8')

        self.assertIn('Continuar relectura', html)
        self.assertNotIn('En pausa mientras', html)

    def test_la_relectura_no_marca_ningun_capitulo_a_medias(self):
        """Es lo que hace que no bloquee: no toca capitulo_en_curso."""
        self.abrir_libre(1)

        self.partida.refresh_from_db()
        self.assertFalse(self.partida.capitulo_en_curso)

    def test_la_seccion_avisa_de_una_relectura_a_medias(self):
        self.abrir_libre(1)

        html = self.client.get(reverse('capitulos')).content.decode('utf-8')

        self.assertIn('Tienes una relectura a medias', html)
        self.assertIn('Continuar relectura', html)
        self.assertIn('Descartar', html)

    def test_no_se_ofrece_releer_lo_que_no_se_ha_jugado(self):
        bruno = User.objects.create_user('bruno', password='clave-de-prueba')
        self.client.force_login(bruno)

        html = self.client.get(reverse('capitulos')).content.decode('utf-8')

        self.assertNotIn('modo=libre', html)

    # -- la pagina del juego --------------------------------------------- #

    def test_la_pagina_del_juego_avisa_de_que_es_una_relectura(self):
        respuesta = self.abrir_libre(1)

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'Repetición libre')
        self.assertContains(respuesta, '&amp;modo=libre')

    def test_jugar_normal_sigue_llevando_a_la_partida_real(self):
        """Con una relectura abierta, "Jugar" no entra en ella."""
        self.abrir_libre(1)

        respuesta = self.client.get(reverse('inicio_juego'), {'capitulo': 2},
                                    follow=True)

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.context['modo'], 'oficial')
        # Y la relectura sigue guardada para retomarla luego.
        self.assertTrue(PartidaLibre.objects.filter(usuario=self.ana).exists())

    def test_la_repeticion_oficial_sigue_sobrescribiendo(self):
        """La otra via no cambia: repetir de forma oficial mueve al jugador."""
        self.abrir_libre(1)

        self.client.get(reverse('inicio_juego'), {'capitulo': 1})

        self.partida.refresh_from_db()
        self.assertEqual(self.partida.capitulo_actual, self.uno)
        self.assertTrue(self.partida.capitulo_en_curso)

    # -- releer es gratis ------------------------------------------------ #

    def gastar_pa(self, cantidad, modo=None):
        cuerpo = {'usuario_id': self.ana.pk, 'cantidad': cantidad}
        if modo is not None:
            cuerpo['modo'] = modo
        return self.client.post(reverse('gastar_puntos'),
                                data=json.dumps(cuerpo),
                                content_type='application/json')

    def saldo(self):
        return self.client.get(reverse('estado_puntos')).json()['saldo']

    def test_releer_no_gasta_pa(self):
        self.abrir_libre(1)
        antes = self.saldo()

        respuesta = self.gastar_pa(25, modo='libre')

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.json()['gastados'], 0)
        self.assertEqual(self.saldo(), antes)

    def test_la_partida_normal_sigue_pagando(self):
        """Lo de al lado no cambia: fuera de la relectura se cobra igual."""
        self.client.post(reverse('recoger_regalo'))
        antes = self.saldo()

        self.gastar_pa(3)

        self.assertEqual(self.saldo(), antes - 3)

    def test_no_se_puede_jugar_gratis_sin_relectura_abierta(self):
        """El intento evidente: decir "modo libre" sin tener ninguna abierta.

        Si bastara con poner la palabra en la petición, cualquiera jugaría su
        partida normal sin pagar. Hay que haber abierto la relectura antes, y
        entonces lo único que se consigue es no pagar dos veces por lo mismo.
        """
        self.assertFalse(PartidaLibre.objects.filter(usuario=self.ana).exists())
        self.client.post(reverse('recoger_regalo'))
        antes = self.saldo()

        self.gastar_pa(10, modo='libre')

        self.assertEqual(self.saldo(), antes - 10)

    def test_releer_con_cero_pa_sigue_siendo_posible(self):
        """Quedarse sin PA no puede impedir releer algo ya pagado."""
        self.client.post(reverse('establecer_puntos'),
                         data=json.dumps({'saldo': 0}),
                         content_type='application/json')
        self.assertEqual(self.saldo(), 0)

        respuesta = self.abrir_libre(1)

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(self.gastar_pa(5, modo='libre').json()['gastados'], 0)
        self.assertEqual(self.saldo(), 0)

    def test_el_juego_sabe_que_la_relectura_es_gratis(self):
        """El guion del navegador tiene que enterarse por la URL."""
        html = self.abrir_libre(1).content.decode('utf-8')

        self.assertIn('&amp;modo=libre', html)
        self.assertIn('no gasta PA', html)


class RegaloDiarioTests(TestCase):
    """Los PA de cada dia, que se recogen pulsando el regalo del contador.

    La regla: abrir la web no ingresa nada; pulsar el regalo ingresa
    PA_DIARIOS una vez por dia natural, por mucho que se pulse; al dia
    siguiente vuelve a aparecer, y lo que no se gasta se acumula.
    """

    def setUp(self):
        self.ana = User.objects.create_user('ana', password='clave-de-prueba')
        self.client.force_login(self.ana)

    def cartera(self):
        return PuntosAccion.objects.get(usuario=self.ana)

    def visitar(self):
        return self.client.get(reverse('portada'))

    def recoger(self):
        return self.client.post(reverse('recoger_regalo'))

    def retrasar_un_dia(self):
        """Deja la cuenta como si el ultimo regalo se hubiera recogido ayer."""
        ayer = timezone.localdate() - datetime.timedelta(days=1)
        PuntosAccion.objects.filter(usuario=self.ana).update(ultima_recarga=ayer)

    # -- el regalo ------------------------------------------------------- #

    def test_entrar_en_la_web_no_ingresa_nada(self):
        """Sólo los PA de bienvenida: el regalo hay que pulsarlo."""
        self.visitar()
        self.client.get(reverse('inventario'))

        self.assertEqual(self.cartera().saldo, settings.PA_INICIALES)
        self.assertIsNone(self.cartera().ultima_recarga)

    def test_una_cuenta_nueva_empieza_con_10_pa(self):
        """Para poder empezar a jugar antes de descubrir el paquete."""
        self.visitar()

        self.assertEqual(settings.PA_INICIALES, 10)
        self.assertEqual(self.cartera().saldo, 10)

    def test_el_regalo_se_suma_a_los_pa_de_bienvenida(self):
        self.visitar()
        self.recoger()

        self.assertEqual(self.cartera().saldo,
                         settings.PA_INICIALES + settings.PA_DIARIOS)

    def test_el_regalo_sale_mientras_no_se_recoge(self):
        for _ in range(2):
            html = self.visitar().content.decode('utf-8')
            self.assertIn('id="pa-regalo"', html)
            self.assertNotRegex(html, r'id="pa-regalo"[^>]*hidden')

    def test_pulsar_el_regalo_ingresa_los_pa(self):
        datos = self.recoger().json()

        self.assertTrue(datos['recogido'])
        self.assertEqual(datos['ingresados'], PA_DIARIOS)
        self.assertEqual(datos['saldo'], PA_INICIALES + PA_DIARIOS)
        self.assertFalse(datos['regalo_disponible'])
        cartera = self.cartera()
        self.assertEqual(cartera.saldo, PA_INICIALES + PA_DIARIOS)
        self.assertEqual(cartera.ultima_recarga, timezone.localdate())

    def test_pulsarlo_otra_vez_no_ingresa_mas(self):
        self.recoger()

        for _ in range(3):
            datos = self.recoger().json()
            self.assertFalse(datos['recogido'])
            self.assertEqual(datos['ingresados'], 0)

        self.assertEqual(self.cartera().saldo, PA_INICIALES + PA_DIARIOS)
        self.assertEqual(self.cartera().total_recargado, PA_DIARIOS)

    def test_una_vez_recogido_se_esconde(self):
        self.recoger()

        html = self.visitar().content.decode('utf-8')

        self.assertRegex(html, r'id="pa-regalo"[^>]*hidden')

    def test_al_dia_siguiente_vuelve_a_salir(self):
        self.recoger()
        self.retrasar_un_dia()

        html = self.visitar().content.decode('utf-8')
        self.assertNotRegex(html, r'id="pa-regalo"[^>]*hidden')
        self.assertEqual(self.cartera().saldo, PA_INICIALES + PA_DIARIOS)   # aun no

        self.recoger()
        self.assertEqual(self.cartera().saldo, PA_INICIALES + PA_DIARIOS * 2)
        self.assertEqual(self.cartera().total_recargado, PA_DIARIOS * 2)

    def test_lo_que_sobra_se_acumula(self):
        """Quien termina el dia con PA de sobra amanece con mas, no con menos."""
        self.recoger()
        gastar(self.ana, 700)
        self.retrasar_un_dia()

        self.recoger()

        self.assertEqual(self.cartera().saldo, PA_INICIALES + PA_DIARIOS - 700 + PA_DIARIOS)

    def test_el_estado_dice_si_hay_regalo(self):
        url = reverse('estado_puntos')
        self.assertTrue(self.client.get(url).json()['regalo_disponible'])
        self.recoger()
        self.assertFalse(self.client.get(url).json()['regalo_disponible'])

    def test_solo_se_recoge_por_post(self):
        self.assertEqual(self.client.get(reverse('recoger_regalo')).status_code, 405)
        self.assertFalse(PuntosAccion.objects.filter(saldo__gt=0).exists())

    def test_sin_sesion_no_hay_regalo(self):
        self.client.logout()

        self.assertNotEqual(self.recoger().status_code, 200)
        self.assertEqual(PuntosAccion.objects.filter(saldo__gt=0).count(), 0)

    def test_a_quien_no_lo_pulsa_no_se_le_ingresa_nada(self):
        bruno = User.objects.create_user('bruno', password='clave-de-prueba')

        self.recoger()   # lo pulsa Ana, no Bruno

        self.assertFalse(PuntosAccion.objects.filter(usuario=bruno, saldo__gt=0).exists())

    # -- la cabecera ----------------------------------------------------- #

    def test_el_nombre_del_saludo_lleva_al_perfil(self):
        """Pulsar el nombre de la cabecera abre el perfil.

        Es donde se cambia ese mismo nombre, asi que es el sitio al que uno
        va buscando cuando lo lee.
        """
        html = self.visitar().content.decode('utf-8')

        self.assertIn('href="%s" class="enlace-perfil"' % reverse('perfil'), html)
        self.assertIn('cuenta: %s' % self.ana.username, html)

    def test_el_enlace_sale_en_todas_las_paginas(self):
        for nombre in ['portada', 'capitulos', 'perfil', 'biblioteca',
                       'inventario', 'tienda', 'ayuda']:
            html = self.client.get(reverse(nombre)).content.decode('utf-8')
            self.assertIn('class="enlace-perfil"', html, nombre)

    def test_la_cabecera_ensena_el_saldo(self):
        self.recoger()

        html = self.visitar().content.decode('utf-8')

        self.assertIn('id="pa-saldo">%d<' % (PA_INICIALES + PA_DIARIOS), html)

    # -- lo que NO cuenta como recogerlo --------------------------------- #

    def test_poner_el_saldo_a_mano_no_recoge_el_regalo(self):
        """El modo de pruebas no debe falsear el regalo.

        Escribir un saldo no gasta el regalo del dia, y recogerlo despues se
        suma a lo escrito, no lo sustituye.
        """
        establecer(self.ana, 5)
        self.assertIsNone(self.cartera().ultima_recarga)

        self.recoger()

        self.assertEqual(self.cartera().saldo, 5 + PA_DIARIOS)


class BonificacionRehacerTests(TestCase):
    """La compensacion por tener que rehacer un capitulo que hemos tocado.

    Son 500 PA, y lo unico que de verdad hay que blindar es que se paguen UNA
    vez: el juego pide la compensacion cada vez que arranca sin poder
    continuar, asi que la ruta recibe llamadas repetidas por diseno.
    """

    URL = '/api/pa/bonificacion-rehacer/'

    def setUp(self):
        self.ana = User.objects.create_user('ana', password='clave-de-prueba')
        self.client.force_login(self.ana)
        # Los capitulos los crean las migraciones, asi que aqui se recogen en
        # vez de crearlos: crearlos otra vez choca con el numero unico.
        self.cap1 = Capitulo.objects.get(numero=1)
        self.cap2 = Capitulo.objects.get(numero=2)
        # Con el regalo del dia ya recogido, que es el estado normal de una
        # cuenta que esta jugando.
        self.client.post(reverse('recoger_regalo'))

    def saldo(self):
        return PuntosAccion.objects.get(usuario=self.ana).saldo

    def pedir(self, capitulo=1, firma='abc'):
        return self.client.post(
            self.URL,
            data=json.dumps({'usuario_id': self.ana.pk,
                             'capitulo': capitulo, 'firma': firma}),
            content_type='application/json')

    # -- el ingreso ------------------------------------------------------ #

    def test_la_primera_vez_ingresa_500(self):
        antes = self.saldo()
        respuesta = self.pedir()

        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.json()
        self.assertTrue(datos['concedida'])
        self.assertEqual(datos['puntos'], 500)
        self.assertEqual(self.saldo(), antes + 500)

    def test_el_saldo_que_devuelve_es_el_de_verdad(self):
        """El contador de la cabecera se queda con esta cifra, no con la suya."""
        antes = self.saldo()
        self.assertEqual(self.pedir().json()['saldo'], antes + 500)

    # -- el candado ------------------------------------------------------ #

    def test_repetirla_no_vuelve_a_pagar(self):
        self.pedir()
        tras_la_primera = self.saldo()

        for _ in range(5):
            respuesta = self.pedir()
            self.assertFalse(respuesta.json()['concedida'])
            self.assertEqual(respuesta.json()['puntos'], 0)

        self.assertEqual(self.saldo(), tras_la_primera)
        self.assertEqual(BonificacionRehacer.objects.count(), 1)

    def test_otro_capitulo_se_compensa_aparte(self):
        """Dos capitulos rotos son dos destrozos distintos."""
        antes = self.saldo()
        self.pedir(capitulo=1)
        self.pedir(capitulo=2)
        self.assertEqual(self.saldo(), antes + 1000)

    def test_volver_a_tocar_el_mismo_capitulo_compensa_otra_vez(self):
        """Firma distinta = version distinta = se le ha vuelto a romper."""
        antes = self.saldo()
        self.pedir(capitulo=1, firma='version-vieja')
        self.pedir(capitulo=1, firma='version-nueva')
        self.assertEqual(self.saldo(), antes + 1000)

    def test_sin_firma_tampoco_se_paga_dos_veces(self):
        """Los guardados antiguos no traen firma, y aun asi solo cobran una vez.

        Es el caso que mas facil se escapa: en SQL dos NULL no son iguales, asi
        que si la firma se guardase como nulo, unique_together no impediria
        nada y bastaria con recargar para ir sumando de 500 en 500.
        """
        antes = self.saldo()
        for _ in range(4):
            self.pedir(capitulo=None, firma=None)
        self.assertEqual(self.saldo(), antes + 500)
        self.assertEqual(BonificacionRehacer.objects.count(), 1)

    # -- quien decide ---------------------------------------------------- #

    def test_sin_sesion_no_se_regala_nada(self):
        self.client.logout()
        respuesta = self.pedir()
        self.assertIn(respuesta.status_code, (401, 403, 302))
        self.assertEqual(BonificacionRehacer.objects.count(), 0)

    def test_la_bonificacion_no_cuenta_como_recarga_del_dia(self):
        """Un regalo no debe dejar a nadie sin sus PA diarios.

        Si bonificar() tocase ultima_recarga, quien recibiera la compensacion
        un dia se quedaria ese dia sin sus 1000 PA, o al reves.
        """
        cartera = PuntosAccion.objects.get(usuario=self.ana)
        recarga_antes = cartera.ultima_recarga

        self.pedir()

        cartera.refresh_from_db()
        self.assertEqual(cartera.ultima_recarga, recarga_antes)

    def test_un_capitulo_inexistente_no_rompe_la_peticion(self):
        respuesta = self.pedir(capitulo=99)
        self.assertEqual(respuesta.status_code, 200)

    def test_un_capitulo_que_no_es_numero_se_rechaza(self):
        respuesta = self.pedir(capitulo='el primero')
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(BonificacionRehacer.objects.count(), 0)


class CartelBonificacionTests(TestCase):
    """El cartel que avisa al jugador de que ha tenido que rehacer un capitulo.

    Lo que de verdad importa aqui es que el aviso NO se pueda perder: los PA se
    ingresan mientras el jugador esta dentro del juego, asi que puede estar
    mirando otra cosa, cambiar de pagina o recargar antes de leer nada.
    """

    URL_PEDIR = '/api/pa/bonificacion-rehacer/'
    URL_CERRAR = '/api/pa/bonificacion-vista/'

    def setUp(self):
        self.ana = User.objects.create_user('ana', password='clave-de-prueba')
        self.client.force_login(self.ana)
        self.cap1 = Capitulo.objects.get(numero=1)

    def conceder(self, capitulo=1, firma='abc'):
        return self.client.post(
            self.URL_PEDIR,
            data=json.dumps({'usuario_id': self.ana.pk,
                             'capitulo': capitulo, 'firma': firma}),
            content_type='application/json').json()

    def cerrar(self, identificador):
        return self.client.post(
            self.URL_CERRAR,
            data=json.dumps({'id': identificador}),
            content_type='application/json')

    def hay_cartel(self, url_nombre='portada'):
        """Mira si la pagina trae el cartel listo para abrirse.

        Se comprueba la etiqueta de datos que pone json_script, que es lo que
        hace que el cartel se abra: el recuadro en si esta siempre en el HTML,
        oculto, y el guion menciona ese mismo identificador siempre. Por eso se
        busca el atributo id= y no el nombre a secas.
        """
        pagina = self.client.get(reverse(url_nombre))
        return b'id="datos-aviso-bonificacion"' in pagina.content

    # -- que salga ------------------------------------------------------- #

    def test_tras_la_compensacion_el_cartel_sale(self):
        self.conceder()
        self.assertTrue(self.hay_cartel())

    def test_sale_en_cualquier_pagina_no_solo_en_la_del_juego(self):
        """Puede irse a otra seccion antes de leerlo, y tiene que perseguirle."""
        self.conceder()
        for pagina in ('portada', 'capitulos', 'inventario', 'tienda'):
            self.assertTrue(self.hay_cartel(pagina),
                            'el cartel no sale en %s' % pagina)

    def test_recargar_no_lo_hace_desaparecer(self):
        self.conceder()
        self.assertTrue(self.hay_cartel())
        self.assertTrue(self.hay_cartel())
        self.assertTrue(self.hay_cartel())

    def test_la_respuesta_trae_lo_que_el_cartel_necesita(self):
        """El juego lo saca en caliente con estos datos, sin recargar."""
        datos = self.conceder()
        self.assertTrue(datos['concedida'])
        self.assertIn('aviso_id', datos)
        self.assertEqual(datos['capitulo'], 1)
        self.assertEqual(datos['titulo_capitulo'], self.cap1.titulo)
        self.assertEqual(datos['puntos'], 500)

    # -- que se cierre --------------------------------------------------- #

    def test_al_cerrarlo_no_vuelve(self):
        datos = self.conceder()
        respuesta = self.cerrar(datos['aviso_id'])

        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue(respuesta.json()['cerrado'])
        self.assertFalse(self.hay_cartel())

    def test_cerrarlo_no_devuelve_los_PA(self):
        """Darlo por leido es solo eso: el saldo no se toca."""
        datos = self.conceder()
        saldo = PuntosAccion.objects.get(usuario=self.ana).saldo
        self.cerrar(datos['aviso_id'])
        self.assertEqual(PuntosAccion.objects.get(usuario=self.ana).saldo, saldo)

    def test_sin_nada_pendiente_no_sale_ningun_cartel(self):
        self.assertFalse(self.hay_cartel())

    # -- que nadie cierre los avisos de otro ----------------------------- #

    def test_no_se_pueden_cerrar_los_avisos_de_otra_cuenta(self):
        datos = self.conceder()

        beto = User.objects.create_user('beto', password='clave-de-prueba')
        self.client.force_login(beto)
        respuesta = self.cerrar(datos['aviso_id'])

        # No se rompe, pero tampoco cierra nada.
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(respuesta.json()['cerrado'])

        self.client.force_login(self.ana)
        self.assertTrue(self.hay_cartel())

    def test_un_id_que_no_es_numero_se_rechaza(self):
        respuesta = self.cerrar('el de antes')
        self.assertEqual(respuesta.status_code, 400)

    # -- el fallo clasico de este proyecto ------------------------------- #

    def test_la_capa_queda_oculta_cuando_no_hay_nada_que_avisar(self):
        """display:flex gana al atributo hidden si no se corrige a mano.

        Ya ha pasado tres veces en este proyecto con otros elementos: el
        recuadro se quedaba visible siempre. La regla que lo arregla tiene que
        estar en la hoja de estilos.
        """
        pagina = self.client.get(reverse('portada')).content.decode('utf-8')
        self.assertIn('.capa-aviso[hidden]', pagina)
        self.assertIn('display: none', pagina)


class GuionesDeLaPaginaTests(TestCase):
    """Que el JavaScript de las paginas llegue entero al navegador.

    Este proyecto ya ha perdido dos veces un bloque <script> entero sin que se
    notase en ningun sitio: una por un salto de linea de verdad dentro de una
    cadena, y otra por escribir la etiqueta de cierre de guion dentro de un
    comentario. El navegador no entiende los comentarios de JavaScript al
    partir el HTML, asi que en cuanto ve esa etiqueta da el bloque por
    terminado y vuelca el resto como texto a la vista del jugador.

    Lo peor es que no da ningun error: simplemente, nada de lo que hubiera en
    ese bloque existe.
    """

    def setUp(self):
        self.ana = User.objects.create_user('ana', password='clave-de-prueba')
        self.client.force_login(self.ana)

    def regiones_de_guion(self, html):
        """Los trozos que el navegador tratara como JavaScript."""
        regiones = []
        posicion = 0
        while True:
            inicio = html.find('<script', posicion)
            if inicio == -1:
                return regiones
            cuerpo = html.find('>', inicio)
            fin = html.find('</script>', cuerpo)
            if fin == -1:
                return regiones
            regiones.append(html[cuerpo + 1:fin])
            posicion = fin + len('</script>')

    def test_el_guion_del_cartel_llega_entero(self):
        """Lo que importa es el FINAL del bloque: si se corta, falta el resto."""
        html = self.client.get(reverse('portada')).content.decode('utf-8')
        regiones = self.regiones_de_guion(html)

        # La funcion que el juego llama desde el iframe esta casi al final del
        # bloque, asi que si el bloque se hubiera partido antes, no estaria.
        completo = any('mostrarAvisoBonificacion' in r and 'abrir(pendiente)' in r
                       for r in regiones)
        self.assertTrue(
            completo,
            'el bloque del cartel no llega entero: algo lo esta cortando')

    def test_nada_de_javascript_se_vuelca_como_texto(self):
        """Si un bloque se parte, su codigo acaba siendo texto de la pagina."""
        html = self.client.get(reverse('portada')).content.decode('utf-8')

        fuera = html
        for region in self.regiones_de_guion(html):
            fuera = fuera.replace(region, '')

        for rastro in ('document.getElementById', 'addEventListener',
                       'JSON.parse', 'function cerrar('):
            self.assertNotIn(
                rastro, fuera,
                'hay JavaScript fuera de todo bloque <script>: %s' % rastro)


class TresCasosDeCapituloCambiadoTests(TestCase):
    """Cuando salta cada aviso, segun donde este el jugador.

    Son tres situaciones y la gracia esta en no confundirlas:

      1. Estas EN el capitulo 1 y cambiamos el 1
         -> se te ha roto la partida: cartel y +500 PA al entrar.
      2. Estas en el 2 y cambiamos el 1, que ya terminaste
         -> no has perdido nada: aviso suave, SIN PA. Los 500 llegan solo si
            decides rejugarlo.
      3. Estas en el 1 y cambiamos el 2, que no has jugado
         -> no pasa nada en absoluto: no puedes echar de menos lo que no viste.
    """

    URL_FIRMAS = '/api/capitulos/firmas/'

    def setUp(self):
        self.ana = User.objects.create_user('ana', password='clave-de-prueba')
        self.client.force_login(self.ana)
        self.cap1 = Capitulo.objects.get(numero=1)
        self.cap2 = Capitulo.objects.get(numero=2)

    # -- utilidades ------------------------------------------------------ #

    def informar(self, firmas):
        """El juego cuenta que version tiene ahora mismo cada capitulo."""
        return self.client.post(
            self.URL_FIRMAS,
            data=json.dumps({'usuario_id': self.ana.pk,
                             'firmas': {str(k): v
                                        for k, v in firmas.items()}}),
            content_type='application/json')

    def dar_por_terminado(self, capitulo, firma):
        CapituloCompletado.objects.update_or_create(
            usuario=self.ana, capitulo=capitulo, defaults={'firma': firma})

    def saldo(self):
        self.client.get(reverse('portada'))
        return PuntosAccion.objects.get(usuario=self.ana).saldo

    def avisos_suaves(self):
        return AvisoCapituloCambiado.objects.filter(
            usuario=self.ana, vista=False).count()

    def compensaciones(self):
        return BonificacionRehacer.objects.filter(usuario=self.ana).count()

    def rejugar(self, numero):
        return self.client.get(
            reverse('inicio_juego') + '?capitulo=%d' % numero)

    # -- caso 3: un capitulo que no ha jugado ---------------------------- #

    def test_cambiar_un_capitulo_que_no_ha_jugado_no_avisa_de_nada(self):
        self.dar_por_terminado(self.cap1, 'v1')
        self.informar({1: 'v1', 2: 'cambiado'})

        self.assertEqual(self.avisos_suaves(), 0)
        self.assertEqual(self.compensaciones(), 0)

    # -- caso 2: un capitulo terminado que cambia ------------------------ #

    def test_cambiar_un_capitulo_terminado_avisa_pero_no_paga(self):
        self.dar_por_terminado(self.cap1, 'v1')
        antes = self.saldo()

        self.informar({1: 'v2'})

        self.assertEqual(self.avisos_suaves(), 1)
        self.assertEqual(self.compensaciones(), 0,
                         'todavia no deberia regalar PA')
        self.assertEqual(self.saldo(), antes)

    def test_el_aviso_suave_sale_en_la_web(self):
        self.dar_por_terminado(self.cap1, 'v1')
        self.informar({1: 'v2'})

        pagina = self.client.get(reverse('portada')).content
        self.assertIn(b'id="datos-aviso-capitulo"', pagina)

    def test_informar_dos_veces_no_duplica_el_aviso(self):
        self.dar_por_terminado(self.cap1, 'v1')
        for _ in range(4):
            self.informar({1: 'v2'})
        self.assertEqual(self.avisos_suaves(), 1)

    def test_al_rejugarlo_entonces_si_se_dan_los_500(self):
        """Es al entrar a rehacerlo cuando de verdad le cuesta tiempo."""
        self.dar_por_terminado(self.cap1, 'v1')
        self.informar({1: 'v2'})
        antes = self.saldo()

        self.rejugar(1)

        self.assertEqual(self.compensaciones(), 1)
        self.assertEqual(self.saldo(), antes + 500)
        self.assertEqual(self.avisos_suaves(), 0, 'el aviso ya ha cumplido')

    def test_rejugarlo_dos_veces_no_paga_dos_veces(self):
        self.dar_por_terminado(self.cap1, 'v1')
        self.informar({1: 'v2'})
        self.rejugar(1)
        tras_la_primera = self.saldo()

        self.rejugar(1)
        self.assertEqual(self.saldo(), tras_la_primera)

    def test_rejugar_un_capitulo_que_NO_ha_cambiado_no_regala_nada(self):
        """Repetir por gusto no paga: solo se compensa lo que hemos roto."""
        self.dar_por_terminado(self.cap1, 'v1')
        self.informar({1: 'v1'})
        antes = self.saldo()

        self.rejugar(1)

        self.assertEqual(self.compensaciones(), 0)
        self.assertEqual(self.saldo(), antes)

    # -- la primera vez, sin firmas apuntadas ---------------------------- #

    def test_los_capitulos_viejos_adoptan_la_firma_en_silencio(self):
        """Nadie debe recibir un aviso por un cambio que no hemos hecho.

        Los capitulos terminados antes de que existieran las firmas no tienen
        ninguna apuntada. Compararla con la actual los daria todos por
        cambiados y avisaria a todo el mundo la primera vez que esto corre.
        """
        self.dar_por_terminado(self.cap1, '')
        self.informar({1: 'v1'})

        self.assertEqual(self.avisos_suaves(), 0)
        completado = CapituloCompletado.objects.get(
            usuario=self.ana, capitulo=self.cap1)
        self.assertEqual(completado.firma, 'v1')

    # -- terminarlo pone la firma al dia --------------------------------- #

    def test_terminar_el_capitulo_apunta_la_version_jugada(self):
        self.informar({1: 'v9'})
        self.client.post(
            '/api/capitulos/completar/',
            data=json.dumps({'usuario_id': self.ana.pk, 'capitulo': 1}),
            content_type='application/json')

        completado = CapituloCompletado.objects.get(
            usuario=self.ana, capitulo=self.cap1)
        self.assertEqual(completado.firma, 'v9')

    # -- los dos carteles no salen a la vez ------------------------------ #

    def test_nunca_salen_los_dos_carteles_juntos(self):
        """Dos ventanas seguidas es una de mas; manda la compensacion."""
        self.dar_por_terminado(self.cap1, 'v1')
        self.informar({1: 'v2'})
        self.client.post(
            '/api/pa/bonificacion-rehacer/',
            data=json.dumps({'usuario_id': self.ana.pk,
                             'capitulo': 2, 'firma': 'x'}),
            content_type='application/json')

        pagina = self.client.get(reverse('portada')).content
        self.assertIn(b'id="datos-aviso-bonificacion"', pagina)
        self.assertNotIn(b'id="datos-aviso-capitulo"', pagina)

    # -- que no se pueda falsear ----------------------------------------- #

    def test_el_jugador_no_puede_marcar_su_capitulo_como_al_dia(self):
        """La firma al completar se lee del servidor, no de la peticion.

        Si se cogiera de lo que manda el navegador, cualquiera podria decir que
        su capitulo ya esta al dia y perderse los avisos, o al reves, cobrar
        compensaciones inventadas.
        """
        self.informar({1: 'v-buena'})
        self.client.post(
            '/api/capitulos/completar/',
            data=json.dumps({'usuario_id': self.ana.pk, 'capitulo': 1,
                             'firma': 'v-inventada'}),
            content_type='application/json')

        completado = CapituloCompletado.objects.get(
            usuario=self.ana, capitulo=self.cap1)
        self.assertEqual(completado.firma, 'v-buena')


class CreditosTests(TestCase):
    """La página de créditos (provisional) y su botón en la barra."""

    def setUp(self):
        self.usuario = User.objects.create_user('lector', password='clave-segura-123')

    def test_pide_iniciar_sesion(self):
        respuesta = self.client.get(reverse('creditos'))
        self.assertEqual(respuesta.status_code, 302)

    def test_se_ve_y_la_barra_la_enlaza(self):
        self.client.login(username='lector', password='clave-segura-123')
        respuesta = self.client.get(reverse('creditos'))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(reverse('creditos'), '/la-botica/creditos/')
        self.assertContains(respuesta, f'href="{reverse("creditos")}"')


class ListaDeMusicaTests(TestCase):
    """La lista de música del perfil: enlaces, añadir, quitar y reproductor."""

    def setUp(self):
        from .models import PerfilUsuario
        self.usuario = User.objects.create_user('melomana', password='clave-segura-123')
        self.client.login(username='melomana', password='clave-segura-123')
        self.ficha = PerfilUsuario.objects.create(usuario=self.usuario)

    def test_reconoce_las_formas_de_enlace_de_youtube(self):
        from .forms import id_de_video_youtube
        for texto in ['https://www.youtube.com/watch?v=dQw4w9WgXcQ',
                      'https://youtu.be/dQw4w9WgXcQ?si=abc',
                      'youtube.com/shorts/dQw4w9WgXcQ',
                      'https://music.youtube.com/watch?v=dQw4w9WgXcQ&list=x',
                      'https://www.youtube.com/watch?list=x&v=dQw4w9WgXcQ',
                      'dQw4w9WgXcQ']:
            self.assertEqual(id_de_video_youtube(texto), 'dQw4w9WgXcQ', texto)
        for texto in ['https://otra.com/watch?v=dQw4w9WgXcQ', 'hola', '']:
            self.assertIsNone(id_de_video_youtube(texto), texto)

    def test_anadir_guarda_el_id_y_el_orden(self):
        self.client.post(reverse('anadir_cancion'),
                         {'enlace': 'https://youtu.be/dQw4w9WgXcQ', 'titulo': ' Uno '})
        self.client.post(reverse('anadir_cancion'),
                         {'enlace': 'https://www.youtube.com/watch?v=aaaaaaaaaaa'})
        canciones = list(self.ficha.canciones.all())
        self.assertEqual([c.video_id for c in canciones], ['dQw4w9WgXcQ', 'aaaaaaaaaaa'])
        self.assertEqual(canciones[0].titulo, 'Uno')
        self.assertEqual(canciones[1].titulo_para_mostrar, 'Vídeo de YouTube')

    def test_enlaces_de_soundcloud_y_de_audio(self):
        from .models import CancionLista
        self.client.post(reverse('anadir_cancion'), {'enlace': 'https://soundcloud.com/artista/tema'})
        self.client.post(reverse('anadir_cancion'), {'enlace': 'https://ejemplo.com/musica/mi%20tema.mp3'})
        sc, mp3 = self.ficha.canciones.all()
        self.assertEqual((sc.origen, sc.url, sc.video_id),
                         (CancionLista.SOUNDCLOUD, 'https://soundcloud.com/artista/tema', ''))
        self.assertEqual(sc.titulo_para_mostrar, 'Canción de SoundCloud')
        self.assertEqual((mp3.origen, mp3.enlace), (CancionLista.AUDIO, 'https://ejemplo.com/musica/mi%20tema.mp3'))
        # Sin título, el nombre del fichero.
        self.assertEqual(mp3.titulo_para_mostrar, 'mi tema.mp3')
        # Y el reproductor recibe lo que necesita para tocarlas.
        musica = self.client.get(reverse('perfil')).context['musica']
        self.assertEqual([(c['origen'], c['url']) for c in musica['canciones']],
                         [('soundcloud', sc.url), ('audio', mp3.url)])

    def test_lo_que_no_es_un_enlace_no_se_guarda(self):
        for texto in ['hola', 'javascript:alert(1)', 'ftp://ejemplo.com/a.mp3']:
            respuesta = self.client.post(reverse('anadir_cancion'), {'enlace': texto}, follow=True)
            self.assertContains(respuesta, 'no parece un enlace')
        self.assertEqual(self.ficha.canciones.count(), 0)

    def test_no_pasa_del_maximo(self):
        from .models import CancionLista
        for n in range(CancionLista.MAXIMO_POR_LISTA):
            CancionLista.objects.create(perfil=self.ficha, video_id='%011d' % n, orden=n)
        self.client.post(reverse('anadir_cancion'), {'enlace': 'dQw4w9WgXcQ'})
        self.assertEqual(self.ficha.canciones.count(), CancionLista.MAXIMO_POR_LISTA)

    def test_solo_se_quitan_canciones_propias(self):
        from .models import CancionLista, PerfilUsuario
        otro = User.objects.create_user('otra', password='clave-segura-123')
        ajena = CancionLista.objects.create(
            perfil=PerfilUsuario.objects.create(usuario=otro), video_id='dQw4w9WgXcQ')
        propia = CancionLista.objects.create(perfil=self.ficha, video_id='aaaaaaaaaaa')

        self.assertEqual(self.client.post(reverse('quitar_cancion', args=[ajena.pk])).status_code, 404)
        self.assertTrue(CancionLista.objects.filter(pk=ajena.pk).exists())
        self.client.post(reverse('quitar_cancion', args=[propia.pk]))
        self.assertFalse(CancionLista.objects.filter(pk=propia.pk).exists())

    def test_el_titulo_del_video_solo_rellena_los_vacios(self):
        from .models import CancionLista
        sin = CancionLista.objects.create(perfil=self.ficha, video_id='aaaaaaaaaaa')
        con = CancionLista.objects.create(perfil=self.ficha, video_id='bbbbbbbbbbb', titulo='Mío')
        for cancion in (sin, con):
            self.client.post(reverse('titular_cancion'),
                             json.dumps({'cancion': cancion.pk, 'titulo': 'De YouTube'}),
                             content_type='application/json')
        sin.refresh_from_db(); con.refresh_from_db()
        self.assertEqual(sin.titulo, 'De YouTube')
        self.assertEqual(con.titulo, 'Mío')

    def test_el_reproductor_sale_donde_toca(self):
        from .models import CancionLista
        CancionLista.objects.create(perfil=self.ficha, video_id='dQw4w9WgXcQ')

        # Apagada: sólo en el perfil, para poder escucharla.
        self.assertContains(self.client.get(reverse('perfil')), 'id="musica-mini"')
        self.assertNotContains(self.client.get(reverse('tienda')), 'id="musica-mini"')

        # Encendida: en toda la web menos en el juego.
        self.ficha.musica_de_fondo = True
        self.ficha.save()
        self.assertContains(self.client.get(reverse('tienda')), 'id="musica-mini"')
        self.assertNotContains(self.client.get(reverse('inicio_juego'), follow=True), 'id="musica-mini"')

    def test_el_perfil_guarda_nombre_de_lista_e_interruptor(self):
        from .models import PerfilUsuario
        datos = {'nombre_visible': '', 'biografia': '', 'fecha_nacimiento': '',
                 'lista_nombre': '  Para leer  ', 'musica_de_fondo': 'on',
                 'redes-TOTAL_FORMS': '0', 'redes-INITIAL_FORMS': '0',
                 'redes-MIN_NUM_FORMS': '0', 'redes-MAX_NUM_FORMS': '5'}
        self.client.post(reverse('perfil'), datos)
        ficha = PerfilUsuario.objects.get(usuario=self.usuario)
        self.assertEqual(ficha.lista_nombre, 'Para leer')
        self.assertTrue(ficha.musica_de_fondo)

    def test_marcar_que_no_se_puede_oir(self):
        from .models import CancionLista, PerfilUsuario
        rota = CancionLista.objects.create(perfil=self.ficha, video_id='aaaaaaaaaaa', titulo='Rota')
        CancionLista.objects.create(perfil=self.ficha, video_id='bbbbbbbbbbb', titulo='Buena')
        self.client.post(reverse('titular_cancion'),
                         json.dumps({'cancion': rota.pk, 'reproducible': False}),
                         content_type='application/json')
        rota.refresh_from_db()
        self.assertIs(rota.reproducible, False)

        # El perfil la enseña marcada, y el reproductor no la intenta.
        respuesta = self.client.get(reverse('perfil'))
        self.assertContains(respuesta, 'cancion-rota')
        self.assertEqual([c['titulo'] for c in respuesta.context['musica']['canciones']], ['Buena'])

        # Una de otra cuenta no se puede marcar.
        ajena = CancionLista.objects.create(
            perfil=PerfilUsuario.objects.create(
                usuario=User.objects.create_user('ajena', password='clave-segura-123')),
            video_id='ccccccccccc')
        r = self.client.post(reverse('titular_cancion'),
                             json.dumps({'cancion': ajena.pk, 'reproducible': False}),
                             content_type='application/json')
        self.assertEqual(r.status_code, 404)
        ajena.refresh_from_db()
        self.assertIsNone(ajena.reproducible)

    def test_las_nuevas_salen_por_comprobar(self):
        self.client.post(reverse('anadir_cancion'), {'enlace': 'dQw4w9WgXcQ'})
        self.assertContains(self.client.get(reverse('perfil')), 'data-comprobar')

    def test_editar_una_cancion(self):
        from .models import CancionLista
        cancion = CancionLista.objects.create(perfil=self.ficha, video_id='aaaaaaaaaaa',
                                              titulo='Viejo', reproducible=False)
        # Sólo el título: el vídeo y lo que se sabía de él se quedan.
        self.client.post(reverse('editar_cancion', args=[cancion.pk]),
                         {'titulo': 'Nuevo', 'enlace': 'https://youtu.be/aaaaaaaaaaa'})
        cancion.refresh_from_db()
        self.assertEqual((cancion.titulo, cancion.video_id, cancion.reproducible),
                         ('Nuevo', 'aaaaaaaaaaa', False))
        # Otro enlace: hay que volver a comprobar si se puede oír.
        self.client.post(reverse('editar_cancion', args=[cancion.pk]),
                         {'titulo': 'Nuevo', 'enlace': 'https://www.youtube.com/watch?v=bbbbbbbbbbb'})
        cancion.refresh_from_db()
        self.assertEqual((cancion.video_id, cancion.reproducible), ('bbbbbbbbbbb', None))
        # Pasar a un audio de otra web.
        self.client.post(reverse('editar_cancion', args=[cancion.pk]),
                         {'titulo': 'Otro', 'enlace': 'https://ejemplo.com/a.ogg'})
        cancion.refresh_from_db()
        self.assertEqual((cancion.origen, cancion.url, cancion.video_id), ('audio', 'https://ejemplo.com/a.ogg', ''))
        # Algo que no es un enlace no cambia nada.
        self.client.post(reverse('editar_cancion', args=[cancion.pk]),
                         {'titulo': 'Mal', 'enlace': 'no es un enlace'})
        cancion.refresh_from_db()
        self.assertEqual(cancion.titulo, 'Otro')

    def test_no_se_editan_canciones_ajenas(self):
        from .models import CancionLista, PerfilUsuario
        ajena = CancionLista.objects.create(
            perfil=PerfilUsuario.objects.create(
                usuario=User.objects.create_user('ajena2', password='clave-segura-123')),
            video_id='ccccccccccc', titulo='Suya')
        r = self.client.post(reverse('editar_cancion', args=[ajena.pk]),
                             {'titulo': 'Mía', 'enlace': 'dQw4w9WgXcQ'})
        self.assertEqual(r.status_code, 404)
        ajena.refresh_from_db()
        self.assertEqual(ajena.titulo, 'Suya')


class LoveOMetroTests(TestCase):
    """El Love-o-metro de los personajes de la biblioteca."""

    def setUp(self):
        self.ana = User.objects.create_user('ana_lom', password='clave-de-prueba')
        self.uno = Capitulo.objects.get(numero=1)
        self.dos = Capitulo.objects.get(numero=2)
        CapituloCompletado.objects.create(usuario=self.ana, capitulo=self.uno)
        PartidaUsuario.objects.create(usuario=self.ana, capitulo_actual=self.dos,
                                      capitulo_en_curso=True)
        self.client.force_login(self.ana)

    def aprecio(self, personaje, decision, puntos, usuario_id=None):
        return self.client.post(
            reverse('apuntar_aprecio'),
            data=json.dumps({'usuario_id': usuario_id or self.ana.pk, 'personaje': personaje,
                             'decision': decision, 'puntos': puntos}),
            content_type='application/json')

    def descubrir(self, clave):
        self.client.post(reverse('descubrir_en_biblioteca'),
                         data=json.dumps({'usuario_id': self.ana.pk, 'clave': clave}),
                         content_type='application/json')

    def total(self, personaje):
        from .biblioteca import love_o_metro_de
        return love_o_metro_de(self.ana).get(personaje, 0)

    def test_suma_y_resta_y_puede_quedar_negativo(self):
        self.assertEqual(self.aprecio('cochero', 'cochero_pregunta', -5).status_code, 200)
        self.aprecio('tio_glen', 'glen_cuarto', 5)
        self.assertEqual(self.total('cochero'), -5)
        self.assertEqual(self.total('tio_glen'), 5)
        self.assertEqual(self.total('oliver'), 0)

    def test_la_misma_decision_no_suma_dos_veces(self):
        self.aprecio('tio_glen', 'glen_cuarto', 5)
        self.aprecio('tio_glen', 'glen_cuarto', 5)
        self.assertEqual(self.total('tio_glen'), 5)
        # Elegir otra respuesta en la misma pregunta la cambia.
        self.aprecio('tio_glen', 'glen_cuarto', -5)
        self.assertEqual(self.total('tio_glen'), -5)

    def test_rechaza_lo_que_no_cuadra(self):
        self.assertEqual(self.aprecio('oliver', 'x', 1000).status_code, 400)
        self.assertEqual(self.aprecio('oliver', 'x', '5').status_code, 400)
        self.assertEqual(self.aprecio('Oliver Malo!', 'x', 5).status_code, 400)
        otro = User.objects.create_user('otro_lom', password='clave-de-prueba')
        self.assertEqual(self.aprecio('oliver', 'x', 5, usuario_id=otro.pk).status_code, 409)
        self.assertEqual(self.total('oliver'), 0)

    def test_repetir_el_capitulo_olvida_sus_decisiones(self):
        # Decisión del capítulo 1 (estaba en el 1) y del 2 (está en el 2).
        PartidaUsuario.objects.filter(usuario=self.ana).update(capitulo_actual=self.uno)
        self.aprecio('cochero', 'cochero_pregunta', -5)
        PartidaUsuario.objects.filter(usuario=self.ana).update(capitulo_actual=self.dos)
        self.aprecio('oliver', 'oliver_disculpa', 5)

        self.client.get(reverse('inicio_juego'), {'capitulo': '2'})

        self.assertEqual(self.total('cochero'), -5)
        self.assertEqual(self.total('oliver'), 0)

    def test_la_ficha_del_personaje_enseña_la_barra(self):
        self.descubrir('tio_glen')
        self.descubrir('cochero')
        self.aprecio('tio_glen', 'glen_cuarto', 5)
        self.aprecio('cochero', 'cochero_pregunta', -5)

        respuesta = self.client.get(reverse('biblioteca_categoria', args=['personajes']))

        self.assertContains(respuesta, 'Love-o-metro', count=None)
        self.assertContains(respuesta, 'lom-positivo')
        self.assertContains(respuesta, 'lom-negativo')
        self.assertContains(respuesta, 'love-o-metro: 10%')
        self.assertContains(respuesta, 'love-o-metro: -10%')
        # En los lugares no hay Love-o-metro.
        lugares = self.client.get(reverse('biblioteca_categoria', args=['lugares']))
        self.assertNotContains(lugares, 'class="love-o-metro')


@override_settings(DEBUG=False)
class PaginasDeErrorTests(TestCase):
    """Las páginas de error con el aspecto de La Botica (errores.py)."""

    def test_formulario_sin_codigo_csrf_sale_la_pagina_de_la_botica(self):
        """Django no comprueba el CSRF en las pruebas salvo que se le pida."""
        cliente = self.client_class(enforce_csrf_checks=True)
        respuesta = cliente.post(reverse('login'),
                                 {'username': 'x', 'password': 'y'})
        self.assertEqual(respuesta.status_code, 403)
        self.assertTemplateUsed(respuesta, 'juego_app/error.html')
        self.assertContains(respuesta, 'Algo ha salido mal', status_code=403)

    def test_404_con_sesion(self):
        usuario = User.objects.create_user('perdida', password='clave-larga-123')
        self.client.force_login(usuario)
        respuesta = self.client.get('/la-botica/esto-no-existe/')
        self.assertEqual(respuesta.status_code, 404)
        self.assertTemplateUsed(respuesta, 'juego_app/error.html')
        self.assertContains(respuesta, 'class="error-grande"', status_code=404)
        self.assertContains(respuesta, 'Página no encontrada', status_code=404)
        self.assertContains(respuesta, reverse('portada'), status_code=404)

    def test_404_sin_sesion_no_saluda_ni_deja_cerrar_sesion(self):
        respuesta = self.client.get('/no-existe/')
        self.assertEqual(respuesta.status_code, 404)
        self.assertContains(respuesta, 'Página no encontrada', status_code=404)
        self.assertNotContains(respuesta, 'class="logout-btn"', status_code=404)

    def test_500_dice_ups(self):
        from django.test import RequestFactory
        from django.contrib.auth.models import AnonymousUser
        from .errores import error_del_servidor
        peticion = RequestFactory().get('/')
        peticion.user = AnonymousUser()
        respuesta = error_del_servidor(peticion)
        self.assertEqual(respuesta.status_code, 500)
        self.assertIn('¡Ups!', respuesta.content.decode())
        self.assertIn('camino inexplorado', respuesta.content.decode())

    def test_500_si_la_pagina_falla_sale_la_de_reserva(self):
        from django.test import RequestFactory
        from .errores import error_del_servidor
        peticion = RequestFactory().get('/')
        with mock.patch('juego_app.errores.render', side_effect=RuntimeError('sin base de datos')):
            respuesta = error_del_servidor(peticion)
        self.assertEqual(respuesta.status_code, 500)
        self.assertIn('¡Ups!', respuesta.content.decode())


class CuentaTests(TestCase):
    """Cambiar la contraseña y eliminar la cuenta, al pie del Perfil."""

    def setUp(self):
        self.ana = User.objects.create_user('ana', password='clave-vieja-123')
        self.client.force_login(self.ana)

    def test_el_perfil_tiene_los_dos_botones(self):
        respuesta = self.client.get(reverse('perfil'))
        self.assertContains(respuesta, 'data-abre="dialogo-contrasena"')
        self.assertContains(respuesta, 'data-abre="dialogo-eliminar"')

    def test_cambia_la_contrasena_sin_cerrar_la_sesion(self):
        respuesta = self.client.post(reverse('cambiar_contrasena'), {
            'old_password': 'clave-vieja-123',
            'new_password1': 'Botica-nueva-2026',
            'new_password2': 'Botica-nueva-2026',
        })
        self.assertRedirects(respuesta, reverse('perfil'))
        self.ana.refresh_from_db()
        self.assertTrue(self.ana.check_password('Botica-nueva-2026'))
        # Sigue dentro.
        self.assertEqual(self.client.get(reverse('perfil')).status_code, 200)

    def test_con_la_actual_mal_no_cambia_y_reabre_la_ventana(self):
        respuesta = self.client.post(reverse('cambiar_contrasena'), {
            'old_password': 'otra',
            'new_password1': 'Botica-nueva-2026',
            'new_password2': 'Botica-nueva-2026',
        })
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'La contraseña actual no es correcta.')
        self.assertContains(respuesta, 'data-abrir-al-cargar')
        self.ana.refresh_from_db()
        self.assertTrue(self.ana.check_password('clave-vieja-123'))

    def test_eliminar_pide_la_contrasena(self):
        respuesta = self.client.post(reverse('eliminar_cuenta'), {'contrasena': 'mal'})
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'La contraseña no es correcta.')
        self.assertTrue(User.objects.filter(pk=self.ana.pk).exists())

    def test_eliminar_borra_la_cuenta_y_lo_suyo(self):
        from .models import PerfilUsuario
        PerfilUsuario.objects.create(usuario=self.ana, biografia='hola')
        respuesta = self.client.post(reverse('eliminar_cuenta'), {'contrasena': 'clave-vieja-123'})
        self.assertRedirects(respuesta, reverse('login'))
        self.assertFalse(User.objects.filter(username='ana').exists())
        self.assertFalse(PerfilUsuario.objects.filter(usuario_id=self.ana.pk).exists())
        # Y la sesión se ha cerrado.
        self.assertEqual(self.client.get(reverse('perfil')).status_code, 302)

    def test_solo_por_post(self):
        self.assertEqual(self.client.get(reverse('eliminar_cuenta')).status_code, 405)
        self.assertEqual(self.client.get(reverse('cambiar_contrasena')).status_code, 405)


class CapituloQueNoSeRepiteAlRecargarTests(TestCase):
    """"?capitulo=N" empieza el capítulo UNA vez, y la web sigue al guardado.

    El fallo: la dirección /jugar/?capitulo=1 se quedaba en la barra. Al
    recargar (o volver atrás, o con otra pestaña abierta) se volvía a empezar
    el capítulo 1: se rebobinaban el inventario y la biblioteca y el 2 salía
    bloqueado, aunque el juego cargase el autoguardado del capítulo 2 y el
    título dijese "Capítulo 1".
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.media_temporal = tempfile.mkdtemp(prefix='tfg-recarga-media-')
        cls.media_aislado = override_settings(MEDIA_ROOT=cls.media_temporal)
        cls.media_aislado.enable()

    @classmethod
    def tearDownClass(cls):
        cls.media_aislado.disable()
        shutil.rmtree(cls.media_temporal, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        ObjetoDeUsuario.objects.all().delete()
        Objeto.objects.all().delete()
        EntradaBiblioteca.objects.all().delete()
        Capitulo.objects.all().delete()
        self.ana = User.objects.create_user('ana', password='clave-de-prueba')
        self.uno = Capitulo.objects.create(
            numero=1, titulo='El despertar',
            etiqueta_renpy='capitulo_1', publicado=True)
        self.dos = Capitulo.objects.create(
            numero=2, titulo='La biblioteca',
            etiqueta_renpy='capitulo_2', publicado=True)
        self.llave = Objeto.objects.create(
            clave='llave', nombre='Llave', capitulo_obtencion=self.uno,
            en_escena=True, publicado=True)
        self.client.force_login(self.ana)

    def completar(self, numero):
        return self.client.post(
            reverse('completar_capitulo'),
            data=json.dumps({'usuario_id': self.ana.pk, 'capitulo': numero}),
            content_type='application/json')

    def partida(self):
        return PartidaUsuario.objects.get(usuario=self.ana)

    def poner_autoguardado(self, numero):
        """Una instantánea como la del navegador, con su auto-1 en `numero`."""
        import io
        import zipfile
        memoria = io.BytesIO()
        with zipfile.ZipFile(memoria, 'w') as guardado:
            guardado.writestr('json', json.dumps({'_capitulo': numero}))
        instantanea = {'formato': 1, 'archivos': [{
            'zona': 'saves', 'nombre': 'auto-1-LT1.save',
            'datos': base64.b64encode(memoria.getvalue()).decode('ascii')}]}
        partida = self.partida()
        partida.archivo_save.save(
            'partida.json', ContentFile(json.dumps(instantanea).encode()))

    def test_pedir_un_capitulo_redirige_a_jugar_a_secas(self):
        respuesta = self.client.get(reverse('inicio_juego'), {'capitulo': '1'})

        self.assertRedirects(respuesta, reverse('inicio_juego'),
                             fetch_redirect_response=False)
        # Y la página siguiente sí le dice al juego que empiece el 1.
        pagina = self.client.get(reverse('inicio_juego'))
        self.assertEqual(pagina.context['capitulo'], 1)

    def test_recargar_no_vuelve_a_empezar_el_capitulo(self):
        self.client.get(reverse('inicio_juego'), {'capitulo': '1'}, follow=True)
        ObjetoDeUsuario.objects.create(usuario=self.ana, objeto=self.llave)

        recarga = self.client.get(reverse('inicio_juego'))

        # Continúa (sin capítulo que empezar) y no rebobina nada.
        self.assertIsNone(recarga.context['capitulo'])
        self.assertTrue(ObjetoDeUsuario.objects.filter(
            usuario=self.ana, objeto=self.llave).exists())

    def test_la_web_sigue_al_autoguardado(self):
        """Web en el 1 a medias, guardado en el 2: manda el guardado."""
        self.completar(1)
        self.client.get(reverse('inicio_juego'), {'capitulo': '2'}, follow=True)
        partida = self.partida()
        partida.capitulo_actual = self.uno     # la web se ha desincronizado
        partida.save()
        self.poner_autoguardado(2)

        respuesta = self.client.get(reverse('inicio_juego'))

        self.assertEqual(self.partida().capitulo_actual, self.dos)
        self.assertContains(
            respuesta, '<h2 class="titulo-juego">Capítulo 2: La biblioteca</h2>',
            html=True)

    def test_el_guardado_no_sirve_para_saltarse_capitulos(self):
        """Sin terminar el 1, un guardado que diga "2" no mueve nada."""
        self.client.get(reverse('inicio_juego'), {'capitulo': '1'}, follow=True)
        self.poner_autoguardado(2)

        self.client.get(reverse('inicio_juego'))

        self.assertEqual(self.partida().capitulo_actual, self.uno)
