"""Los PA (Puntos de Acción) con los que se avanza en la historia.

Vive en su propio fichero, como capitulos.py, biblioteca.py e inventario.py:
recibe un usuario y devuelve datos, sin tocar peticiones ni plantillas.

Tres reglas, y las tres se cumplen aquí y no en el navegador:

- Se pueden recoger PA_DIARIOS una vez por día natural, pulsando el regalo que
  sale junto al contador. No llegan solos: hasta que no se pulsa, el regalo
  sigue ahí esperando. Pulsarlo otra vez el mismo día no ingresa nada más.
- Cada paso de la historia cuesta 1 PA.
- Con el saldo a cero no se avanza.

Que el saldo lo lleve el servidor es lo que hace que la regla valga de algo: si
viviera en el navegador, bastaría con borrar el almacenamiento local para tener
PA infinitos.
"""

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from .models import PuntosAccion

# Cuántos PA trae el regalo de cada día.
PA_DIARIOS = getattr(settings, 'PA_DIARIOS', 1000)


def _dia_de_hoy():
    """El día natural según la zona horaria del proyecto (Europe/Madrid).

    Se usa la hora local y no UTC para que el día cambie a medianoche en
    España, que es cuando el jugador espera que le toquen PA nuevos. Con UTC,
    en horario de verano el corte le caería a las dos de la madrugada.
    """
    return timezone.localdate()


def cartera_de(usuario):
    """La cartera de la cuenta, creándola si es la primera vez.

    Una cuenta nueva empieza con PA_INICIALES (core_web/settings.py): unos
    pocos PA para empezar a jugar, que al gastarse llevan al jugador al
    paquete del regalo diario.
    """
    cartera, _ = PuntosAccion.objects.get_or_create(
        usuario=usuario, defaults={'saldo': settings.PA_INICIALES})
    return cartera


def regalo_disponible(cartera):
    """Si hoy todavía no se ha recogido el regalo de PA."""
    return cartera.ultima_recarga != _dia_de_hoy()


def recoger_regalo_diario(usuario):
    """Ingresa los PA del regalo del día, si no se han recogido ya. Devuelve (cartera, recogido).

    Lo llama sólo la ruta del regalo, al pulsarlo. Es idempotente dentro del
    mismo día: lo que decide es la fecha guardada en ultima_recarga, no
    cuántas veces se pulse. Un doble clic, o dos pestañas pulsándolo a la vez,
    ingresan los PA una sola vez.

    Los PA se SUMAN a lo que quedara, no sustituyen el saldo: quien termina el
    día con 300 sin gastar amanece con 1300. Si prefieres que cada día empiece
    con la cifra exacta, cambia el F('saldo') + PA_DIARIOS de abajo por
    PA_DIARIOS a secas.
    """
    hoy = _dia_de_hoy()

    # Primero se mira sin bloquear nada: si ya se ha recogido hoy, no hay
    # nada que escribir.
    cartera = cartera_de(usuario)
    if cartera.ultima_recarga == hoy:
        return cartera, False

    # Toca ingresar. Se repite la comprobación dentro de la transacción y con
    # la fila bloqueada: si llegan dos clics a la vez, los dos pasan de aquí,
    # pero sólo el primero encuentra la fecha sin poner y sólo él ingresa.
    with transaction.atomic():
        cartera = (PuntosAccion.objects
                   .select_for_update()
                   .get(pk=cartera.pk))
        if cartera.ultima_recarga == hoy:
            return cartera, False

        PuntosAccion.objects.filter(pk=cartera.pk).update(
            saldo=F('saldo') + PA_DIARIOS,
            total_recargado=F('total_recargado') + PA_DIARIOS,
            ultima_recarga=hoy,
        )

    cartera.refresh_from_db()
    return cartera, True


def gastar(usuario, cantidad=1):
    """Descuenta PA por avanzar en la historia. Devuelve (cartera, gastados).

    "gastados" es cuántos se han descontado de verdad, que puede ser menos de
    los pedidos si no había saldo para tanto, y 0 si estaba a cero. El cliente
    se queda con el saldo que devuelve el servidor, nunca con el suyo: así, si
    alguien trastea con el JavaScript para no descontar, lo único que consigue
    es que su pantalla mienta un rato hasta la siguiente respuesta.

    El descuento va dentro de una transacción con la fila bloqueada porque el
    juego manda los gastos agrupados y a la vez que el autoguardado: sin el
    bloqueo, dos peticiones que se cruzasen podrían leer el mismo saldo y
    descontar una sola vez.
    """
    try:
        cantidad = int(cantidad)
    except (TypeError, ValueError):
        cantidad = 0
    if cantidad <= 0:
        return cartera_de(usuario), 0

    cartera = cartera_de(usuario)

    with transaction.atomic():
        cartera = (PuntosAccion.objects
                   .select_for_update()
                   .get(pk=cartera.pk))

        # Nunca por debajo de cero: el saldo es un PositiveIntegerField, y de
        # todas formas "deber PA" no significaría nada.
        gastados = min(cantidad, cartera.saldo)
        if gastados:
            PuntosAccion.objects.filter(pk=cartera.pk).update(
                saldo=F('saldo') - gastados,
                total_gastado=F('total_gastado') + gastados,
            )

    cartera.refresh_from_db()
    return cartera, gastados


def establecer(usuario, saldo):
    """Pone el saldo en una cifra exacta. Sólo para pruebas.

    Es lo que hay detrás de poder pulsar el contador de PA y escribir un
    número. Está pensado para comprobar a mano qué pasa al llegar a cero sin
    tener que dar mil clics, y se apaga con PA_EDITABLE=False en settings.py
    (ver la vista que la llama).

    No toca ultima_recarga a propósito: cambiar el saldo a mano no debe
    hacer creer al sistema que hoy ya se ha recargado, ni al revés.
    """
    saldo = max(0, int(saldo))

    cartera = cartera_de(usuario)
    PuntosAccion.objects.filter(pk=cartera.pk).update(saldo=saldo)
    cartera.refresh_from_db()
    return cartera


def estado(cartera):
    """Los datos del saldo que se le mandan al navegador."""
    return {
        'ok': True,
        # Va aquí para que el guion del iframe sepa de qué cuenta es la
        # partida sin tener que escribirlo en la build: así, al cambiar de
        # cuenta en el mismo navegador, lo que manda es la sesión.
        'usuario_id': cartera.usuario_id,
        'saldo': cartera.saldo,
        'sin_puntos': cartera.sin_puntos,
        'pa_diarios': PA_DIARIOS,
        # Con esto, el guion del juego sabe si debe pintar el chivato de
        # diagnóstico en una esquina. Ver PA_EDITABLE en settings.py.
        'editable': getattr(settings, 'PA_EDITABLE', False),
        # Si el regalo de hoy sigue sin recoger: la cabecera lo enseña o lo
        # esconde con esto.
        'regalo_disponible': regalo_disponible(cartera),
        'ultima_recarga': (cartera.ultima_recarga.isoformat()
                           if cartera.ultima_recarga else None),
    }


PA_BONIFICACION_REHACER = getattr(settings, 'PA_BONIFICACION_REHACER', 500)


def bonificar(usuario, cantidad):
    """Ingresa PA de regalo. Devuelve (cartera, ingresados).

    Se usa para compensar al jugador cuando un cambio en el juego le obliga a
    rehacer un capítulo. Va por la misma puerta que el regalo diario, con la
    fila bloqueada y sumando con F(), para que dos peticiones cruzadas no se
    pisen el saldo.

    No toca ultima_recarga: una compensación no es el regalo del día, y
    confundirlos dejaría a alguien sin sus PA diarios.
    """
    try:
        cantidad = int(cantidad)
    except (TypeError, ValueError):
        cantidad = 0
    if cantidad <= 0:
        return cartera_de(usuario), 0

    cartera = cartera_de(usuario)

    with transaction.atomic():
        cartera = (PuntosAccion.objects
                   .select_for_update()
                   .get(pk=cartera.pk))
        PuntosAccion.objects.filter(pk=cartera.pk).update(
            saldo=F('saldo') + cantidad,
            total_recargado=F('total_recargado') + cantidad,
        )

    cartera.refresh_from_db()
    return cartera, cantidad
