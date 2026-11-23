"""Signo del zodiaco a partir de una fecha de nacimiento.

Vive en su propio fichero, como capitulos.py, para poder probarlo sin
navegador: recibe una fecha y devuelve datos, sin tocar peticiones ni
plantillas.

La tabla de abajo es además la que se le pasa al navegador (con json_script)
para que la página vaya diciendo el signo mientras el jugador toquetea el
calendario, antes de guardar. Así el dato sale de un único sitio: si algún día
se corrige un tramo, se corrige aquí y cambia en los dos lados.
"""

# Cada tramo va de (mes, día) a (mes, día), ambos incluidos. Son las fechas
# del zodiaco tropical, que es el que usa la astrología occidental y el que
# espera cualquiera que mire un horóscopo de revista.
from django.utils.translation import gettext_lazy

SIGNOS = [
    {'clave': 'aries', 'nombre': gettext_lazy('Aries'), 'simbolo': '♈',
     'elemento': gettext_lazy('Fuego'), 'inicio': [3, 21], 'fin': [4, 19],
     'rango': gettext_lazy('del 21 de marzo al 19 de abril')},
    {'clave': 'tauro', 'nombre': gettext_lazy('Tauro'), 'simbolo': '♉',
     'elemento': gettext_lazy('Tierra'), 'inicio': [4, 20], 'fin': [5, 20],
     'rango': gettext_lazy('del 20 de abril al 20 de mayo')},
    {'clave': 'geminis', 'nombre': gettext_lazy('Géminis'), 'simbolo': '♊',
     'elemento': gettext_lazy('Aire'), 'inicio': [5, 21], 'fin': [6, 20],
     'rango': gettext_lazy('del 21 de mayo al 20 de junio')},
    {'clave': 'cancer', 'nombre': gettext_lazy('Cáncer'), 'simbolo': '♋',
     'elemento': gettext_lazy('Agua'), 'inicio': [6, 21], 'fin': [7, 22],
     'rango': gettext_lazy('del 21 de junio al 22 de julio')},
    {'clave': 'leo', 'nombre': gettext_lazy('Leo'), 'simbolo': '♌',
     'elemento': gettext_lazy('Fuego'), 'inicio': [7, 23], 'fin': [8, 22],
     'rango': gettext_lazy('del 23 de julio al 22 de agosto')},
    {'clave': 'virgo', 'nombre': gettext_lazy('Virgo'), 'simbolo': '♍',
     'elemento': gettext_lazy('Tierra'), 'inicio': [8, 23], 'fin': [9, 22],
     'rango': gettext_lazy('del 23 de agosto al 22 de septiembre')},
    {'clave': 'libra', 'nombre': gettext_lazy('Libra'), 'simbolo': '♎',
     'elemento': gettext_lazy('Aire'), 'inicio': [9, 23], 'fin': [10, 22],
     'rango': gettext_lazy('del 23 de septiembre al 22 de octubre')},
    {'clave': 'escorpio', 'nombre': gettext_lazy('Escorpio'), 'simbolo': '♏',
     'elemento': gettext_lazy('Agua'), 'inicio': [10, 23], 'fin': [11, 21],
     'rango': gettext_lazy('del 23 de octubre al 21 de noviembre')},
    {'clave': 'sagitario', 'nombre': gettext_lazy('Sagitario'), 'simbolo': '♐',
     'elemento': gettext_lazy('Fuego'), 'inicio': [11, 22], 'fin': [12, 21],
     'rango': gettext_lazy('del 22 de noviembre al 21 de diciembre')},
    # Capricornio es el único tramo que se parte en dos por el cambio de año:
    # empieza en diciembre y termina en enero. Por eso signo_de() no puede
    # limitarse a comparar "inicio <= fecha <= fin".
    {'clave': 'capricornio', 'nombre': gettext_lazy('Capricornio'), 'simbolo': '♑',
     'elemento': gettext_lazy('Tierra'), 'inicio': [12, 22], 'fin': [1, 19],
     'rango': gettext_lazy('del 22 de diciembre al 19 de enero')},
    {'clave': 'acuario', 'nombre': gettext_lazy('Acuario'), 'simbolo': '♒',
     'elemento': gettext_lazy('Aire'), 'inicio': [1, 20], 'fin': [2, 18],
     'rango': gettext_lazy('del 20 de enero al 18 de febrero')},
    {'clave': 'piscis', 'nombre': gettext_lazy('Piscis'), 'simbolo': '♓',
     'elemento': gettext_lazy('Agua'), 'inicio': [2, 19], 'fin': [3, 20],
     'rango': gettext_lazy('del 19 de febrero al 20 de marzo')},
]

# Índice por clave, para recuperar el signo guardado sin recorrer la lista.
POR_CLAVE = {signo['clave']: signo for signo in SIGNOS}


def signo_de(fecha):
    """Devuelve el diccionario del signo que corresponde a esa fecha.

    Sólo mira el mes y el día: el año da igual, y de hecho el 29 de febrero
    entra en Piscis como cualquier otro día de ese tramo.

    Devuelve None si no se le pasa fecha, que es el caso de quien todavía no
    ha rellenado su cumpleaños.
    """
    if fecha is None:
        return None

    dia_del_ano = (fecha.month, fecha.day)

    for signo in SIGNOS:
        inicio = (signo['inicio'][0], signo['inicio'][1])
        fin = (signo['fin'][0], signo['fin'][1])

        if inicio <= fin:
            # Tramo normal, dentro del mismo año natural.
            if inicio <= dia_del_ano <= fin:
                return signo
        elif dia_del_ano >= inicio or dia_del_ano <= fin:
            # Tramo a caballo del cambio de año (Capricornio): vale tanto
            # estar después del inicio de diciembre como antes del fin de enero.
            return signo

    # Inalcanzable: los doce tramos cubren el año entero sin huecos. Está aquí
    # para que un error al editar la tabla se note como "sin signo" y no como
    # una excepción a media página.
    return None


def signo_por_clave(clave):
    """Recupera un signo por su clave, o None si la clave no existe."""
    return POR_CLAVE.get(clave)
