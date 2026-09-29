"""Pruebas de la sincronización de la partida con la cuenta.

Lo que se comprueba aquí es que el progreso de un jugador no pueda acabar
dentro de la cuenta de otro. El caso real que motivó estas pruebas: dejar el
juego abierto en una pestaña, registrarse con otra cuenta en otra pestaña y
encontrarse la historia del jugador anterior ya empezada. La cookie de sesión
es única para todo el navegador, así que la pestaña vieja seguía guardando y
el servidor escribía esa partida en la cuenta recién creada.
"""

import base64
import json
import os
import shutil
import tempfile

from unittest import mock

from django.contrib.auth.models import User
from django.http import UnreadablePostError
from django.test import TestCase, override_settings
from django.urls import reverse

from .biblioteca import entradas_de_categoria, resumen_de_biblioteca
from .capitulos import capitulo_jugable, estado_de_capitulos
from .inventario import inventario_de, sincronizar_inventario
from .models import (Capitulo, CapituloCompletado, EntradaBiblioteca, Noticia,
                     Objeto, ObjetoDeUsuario, PartidaUsuario)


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

    def test_empezar_a_repetir_el_1_adelanta_el_2_al_momento(self):
        """No hay que terminar la repetición para que el 2 se actualice."""
        self.client.force_login(self.ana)
        self.completar({'usuario_id': self.ana.pk, 'capitulo': 1})
        self.completar({'usuario_id': self.ana.pk, 'capitulo': 2})

        # Pulsa "Repetir capítulo 1", pero todavía no lo ha terminado.
        self.client.get(reverse('inicio_juego'), {'capitulo': '1'})

        filas = {f['numero']: f for f in estado_de_capitulos(self.ana)}

        self.assertEqual(filas[1]['estado'], 'repetir')
        self.assertEqual(filas[2]['estado'], 'empezar')
        self.assertEqual(filas[2]['texto_boton'], 'Empezar capítulo')
        self.assertFalse(filas[2]['atenuado'])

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

        permitido = self.client.get(reverse('inicio_juego'), {'capitulo': '1'})
        bloqueado = self.client.get(reverse('inicio_juego'), {'capitulo': '2'})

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
        self.assertIn('/accounts/login/', respuesta.url)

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


class PortadaTests(TestCase):
    """La portada hace las veces de menú principal."""

    def setUp(self):
        # La migración de datos deja noticias creadas: las pruebas montan las
        # suyas para no depender de ellas.
        Noticia.objects.all().delete()

        self.ana = User.objects.create_user('ana', password='clave-de-prueba')
        self.url = reverse('portada')

    def test_la_portada_es_la_raiz_y_el_juego_se_ha_mudado(self):
        self.assertEqual(self.url, '/')
        self.assertEqual(reverse('inicio_juego'), '/jugar/')

    def test_pide_iniciar_sesion(self):
        respuesta = self.client.get(self.url)

        self.assertEqual(respuesta.status_code, 302)
        self.assertIn('/accounts/login/', respuesta.url)

    def test_muestra_solo_las_noticias_publicadas(self):
        Noticia.objects.create(titulo='NOTICIA-VISIBLE', cuerpo='Se ve.')
        Noticia.objects.create(titulo='NOTICIA-OCULTA', cuerpo='Borrador.',
                               publicada=False)
        self.client.force_login(self.ana)

        respuesta = self.client.get(self.url)

        self.assertContains(respuesta, 'NOTICIA-VISIBLE')
        self.assertNotContains(respuesta, 'NOTICIA-OCULTA')

    def test_las_destacadas_salen_primero(self):
        Noticia.objects.create(titulo='NOTICIA-NORMAL', cuerpo='x')
        Noticia.objects.create(titulo='NOTICIA-ARRIBA', cuerpo='y',
                               destacada=True)
        self.client.force_login(self.ana)

        html = self.client.get(self.url).content.decode('utf-8')

        self.assertLess(html.index('NOTICIA-ARRIBA'),
                        html.index('NOTICIA-NORMAL'))

    def test_lleva_al_juego_y_a_los_capitulos(self):
        self.client.force_login(self.ana)

        respuesta = self.client.get(self.url)

        self.assertContains(respuesta, 'href="%s"' % reverse('inicio_juego'))
        self.assertContains(respuesta, 'href="%s"' % reverse('capitulos'))

    def test_si_no_hay_noticias_lo_dice(self):
        self.client.force_login(self.ana)

        self.assertContains(self.client.get(self.url), 'no hay novedades')


class InventarioYBibliotecaTests(TestCase):
    """Qué pasa con lo coleccionado al repetir un capítulo.

    La pregunta que originó estas pruebas: si termino el capítulo 1 y luego le
    doy a rehacerlo, ¿pierdo sus objetos?

    Son dos mecanismos distintos y conviene no confundirlos:

    - PROTECT actúa al BORRAR filas del catálogo, y sólo entonces.
    - Que un objeto no se dé dos veces lo garantiza el unique_together de
      ObjetoDeUsuario, más la entrega por capítulos alcanzados.

    Rehacer un capítulo no borra nada, así que no toca lo primero.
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

    def test_repetir_un_capitulo_no_quita_sus_objetos(self):
        self.jugar(1)
        self.terminar(1)
        llevaba, _ = self.abrir_inventario()
        self.assertIn('linterna_bolsillo', llevaba)

        # Vuelve a empezar el capítulo 1 desde cero.
        self.jugar(1)

        sigue_llevando, _ = self.abrir_inventario()
        self.assertEqual(sorted(llevaba), sorted(sigue_llevando))

    def test_repetir_un_capitulo_no_duplica_sus_objetos(self):
        self.jugar(1)
        self.terminar(1)
        self.abrir_inventario()

        for _ in range(4):        # lo rehace cuatro veces
            self.jugar(1)
            self.terminar(1)
            self.abrir_inventario()

        self.assertEqual(
            ObjetoDeUsuario.objects.filter(usuario=self.ana).count(),
            Objeto.objects.filter(capitulo_obtencion=self.uno).count(),
        )

    def test_un_objeto_ya_gastado_no_vuelve_al_repetir(self):
        """La llave se coge en el 1 y se gasta en el 2."""
        self.jugar(1)
        self.terminar(1)
        self.jugar(2)
        self.terminar(2)

        _, usados = self.abrir_inventario()
        self.assertIn('llave_oxidada', usados)

        self.jugar(1)             # rehace el capítulo donde se cogía

        lleva, usados = self.abrir_inventario()
        self.assertNotIn('llave_oxidada', lleva)
        self.assertIn('llave_oxidada', usados)

    def test_repetir_no_borra_lo_descubierto_en_la_biblioteca(self):
        self.jugar(1)
        self.terminar(1)
        self.jugar(2)
        self.terminar(2)
        antes = {f['nombre']: f['descubiertas'] for f in resumen_de_biblioteca(self.ana)}

        self.jugar(1)

        despues = {f['nombre']: f['descubiertas'] for f in resumen_de_biblioteca(self.ana)}
        self.assertEqual(antes, despues)

    # -- la otra regla: un objeto perdido vuelve ------------------------ #

    def test_un_objeto_perdido_por_un_fallo_vuelve_al_recargar(self):
        self.jugar(1)
        self.terminar(1)

        self.abrir_inventario()              # se le entregan sus objetos

        ObjetoDeUsuario.objects.filter(
            usuario=self.ana, objeto__clave='linterna_bolsillo').delete()
        # Mirando sin sincronizar se ve el hueco que dejo el fallo.
        self.assertNotIn('linterna_bolsillo', self.claves_sin_tocar_nada()[0])

        sincronizar_inventario(self.ana)     # equivale a recargar la página

        self.assertIn('linterna_bolsillo', self.claves_sin_tocar_nada()[0])

    # -- la protección del catálogo ------------------------------------- #

    def test_no_se_puede_borrar_un_capitulo_con_progreso_detras(self):
        """El fallo que costó las fichas y los objetos de la base real.

        Antes esto borraba en silencio los capítulos completados de TODAS las
        cuentas, las fichas de la biblioteca y el catálogo de objetos.
        """
        from django.db.models import ProtectedError

        self.jugar(1)
        self.terminar(1)

        with self.assertRaises(ProtectedError):
            Capitulo.objects.all().delete()

        self.assertEqual(Capitulo.objects.count(), 3)
        self.assertTrue(CapituloCompletado.objects.filter(usuario=self.ana).exists())
        self.assertEqual(EntradaBiblioteca.objects.count(), 12)
        self.assertEqual(Objeto.objects.count(), 5)

    def test_no_se_puede_borrar_un_objeto_que_alguien_lleva(self):
        from django.db.models import ProtectedError

        self.jugar(1)
        self.terminar(1)
        self.abrir_inventario()              # ahora si lo lleva encima

        with self.assertRaises(ProtectedError):
            Objeto.objects.filter(clave='linterna_bolsillo').delete()

        self.assertTrue(Objeto.objects.filter(clave='linterna_bolsillo').exists())
