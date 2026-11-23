"""Transcripción del sindarin (élfico) a tengwar, el alfabeto élfico de Tolkien.

El élfico de La Botica es un guiño, y se escribe con las letras de El Señor
de los Anillos. Las traducciones se escriben en letras latinas (en el .po de
"sjn" y en traducciones_contenido.json, que es donde se editan) y se pasan a
tengwar al compilarlas (python manage.py traducciones compilar), al enseñar
el contenido de la base de datos y al generar las traducciones del juego.

Se usa el MODO DE BELERIAND, el que usó Tolkien para el sindarin en la Puerta
de Moria: cada vocal es una letra propia (y no un acento encima de la
consonante, como en otros modos), así que se lee de izquierda a derecha sin
más. Las vocales largas (á, â...) llevan el acento largo (andaith).

Los caracteres son los del área de uso privado que usan las fuentes tengwar
modernas (el mapeo de Free Tengwar / CSUR), y la web y el juego los dibujan
con la fuente Alcarin Tengwar (licencia SIL OFL, en static/juego_app/fonts y
en TFG_Videojuego/game/fonts).

No se tocan: los marcadores (%(n)s, %d, [jugador!q], {i}...), las etiquetas
HTML, los enlaces, los números y los nombres de marcas o siglas (YouTube,
JPG, PA...), que se quedan en letras latinas.
"""

import re

LETRAS = {
    # Consonantes (modo de Beleriand).
    't': '', 'p': '', 'c': '', 'k': '',
    'd': '', 'b': '', 'g': '',
    'th': '', 'f': '', 'ph': '', 'ch': '',
    'dh': '', 'v': '', 'gh': '',
    'n': '', 'm': '', 'ng': '',
    'nn': '', 'mm': '', 'w': '',
    'r': '', 'rh': '', 'l': '', 'lh': '',
    's': '', 'ss': '', 'h': '', 'hw': '',
    'gw': '', 'qu': '', 'mh': '',
    'x': '', 'z': '', 'j': '',
    # Vocales: letras propias en este modo.
    'a': '', 'e': '', 'i': '', 'o': '',
    'u': '', 'y': '',
}
DIGRAFOS = ('th', 'ph', 'ch', 'dh', 'gh', 'ng', 'nn', 'mm', 'rh', 'lh', 'ss',
            'hw', 'gw', 'qu', 'mh')
ACENTO_LARGO = ''
LARGAS = {'á': 'a', 'â': 'a', 'é': 'e', 'ê': 'e', 'ë': 'e', 'í': 'i', 'î': 'i',
          'ó': 'o', 'ô': 'o', 'ú': 'u', 'û': 'u', 'ý': 'y', 'ŷ': 'y'}
SIGNOS = {'...': '', '…': '', ',': '', ';': '',
          '.': '', ':': '', '!': '', '?': '',
          '«': '', '»': '', '“': '', '”': ''}

# Nombres de marcas, programas y teclas: se quedan en letras latinas.
NOMBRES_LATINOS = {
    'python', 'html', 'claude', 'code', 'open', 'tokio', 'school', 'eldarya',
    'beemoov', 'instagram', 'twitch', 'discord', 'bluesky', 'tumblr',
    'spotify', 'bandcamp', 'apple', 'music', 'enter', 'escape', 'tab',
    'ctrl', 'visual', 'novel', 'otome', 'pixabay', 'artstation', 'ebunny',
    'montogoronto', 'sync', 'vibe', 'coding', 'gif', 'jpg', 'png', 'webp',
    'renpy', 'start', 'guide', 'sticks', 'stick',
}

# Lo que no se transcribe nunca: marcadores de Python y de Ren'Py, etiquetas
# HTML, entidades, enlaces, dominios, extensiones de fichero, números y
# saltos escapados.
_PROTEGIDO = re.compile(
    r"""(%\([^)]*\)[sd]|%[a-zA-Z%]|<[^>]+>|\{[^}]*\}|\[[^\]]*\]|&\w+;|\\n|\\"|"""
    r"""https?://\S+|[\w-]+(?:\.[\w-]+)*\.(?:com|io|net|org|es)\S*|\.(?:mp3|ogg|wav|m4a)\b|"""
    r"""\d+(?:[.,:]\d+)*)""")
_PALABRA = re.compile(r"[A-Za-zÀ-ÿŷ'’]+")


def _letras(palabra):
    salida = []
    p = palabra.lower().replace("'", '').replace('’', '')
    i = 0
    while i < len(p):
        dos = p[i:i + 2]
        if dos in DIGRAFOS:
            salida.append(LETRAS[dos])
            i += 2
            continue
        letra = p[i]
        if letra in LARGAS:
            salida.append(LETRAS[LARGAS[letra]] + ACENTO_LARGO)
        elif letra in LETRAS:
            salida.append(LETRAS[letra])
        else:
            salida.append(letra)
        i += 1
    return ''.join(salida)


def _se_queda_latina(palabra):
    limpia = palabra.replace("'", '').replace('’', '')
    if limpia.lower() in NOMBRES_LATINOS:
        return True
    # Siglas (PA, IA, MB...) y nombres con mayúsculas por dentro (YouTube).
    return any(c.isupper() for c in limpia[1:])


def _signos(texto):
    for latino, tengwar in SIGNOS.items():
        texto = texto.replace(latino, tengwar)
    return texto


def _trozo(texto):
    """Un trozo sin marcadores: palabras a tengwar y signos de puntuación."""
    salida = []
    ultimo = 0
    for m in _PALABRA.finditer(texto):
        salida.append(_signos(texto[ultimo:m.start()]))
        palabra = m.group(0)
        salida.append(palabra if _se_queda_latina(palabra) else _letras(palabra))
        ultimo = m.end()
    salida.append(_signos(texto[ultimo:]))
    return ''.join(salida)


def transcribir(texto):
    """El texto sindarin en tengwar (modo de Beleriand)."""
    if not texto:
        return texto
    partes = _PROTEGIDO.split(texto)
    # split con un grupo: los impares son lo protegido, que se deja igual.
    return ''.join(parte if i % 2 else _trozo(parte) for i, parte in enumerate(partes))
