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
import shutil
import tempfile

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import PartidaUsuario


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

    def test_cargar_identifica_siempre_la_cuenta(self):
        """El cliente necesita el usuario_id para marcar sus subidas."""
        self.client.force_login(self.bruno)

        cuerpo = self.client.get(self.url_cargar).json()

        self.assertEqual(cuerpo['usuario_id'], self.bruno.pk)
