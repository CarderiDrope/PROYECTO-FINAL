"""Catálogos de traducción de la web, sin necesidad de GNU gettext.

Django los hace con makemessages y compilemessages, pero esos dos piden las
herramientas de GNU gettext (xgettext, msgfmt), que en Windows no vienen
instaladas. Este comando hace lo mismo con Python:

    python manage.py traducciones extraer
        Busca los textos marcados para traducir en las plantillas
        ({% translate %}, {% blocktranslate %}) y en el código (gettext,
        gettext_lazy, _...) y actualiza juego_app/locale/<idioma>/
        LC_MESSAGES/django.po: añade los nuevos con la traducción vacía,
        conserva las que ya había y aparta como obsoletas las que ya no se
        usan.

    python manage.py traducciones compilar
        Convierte cada django.po en el django.mo que lee Django.

    python manage.py traducciones importar <idioma> <fichero.json>
        Mete en el .po de ese idioma las traducciones de un JSON
        {"texto original": "traducción"}.

Para las plantillas se usa el mismo traductor de plantillas que usa
makemessages (django.utils.translation.template.templatize), así que los
textos salen exactamente como Django los busca después.
"""

import ast
import json
import re
import struct
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils.translation.template import templatize

from juego_app.tengwar import transcribir

# Idiomas que se escriben con el alfabeto élfico (ver juego_app/tengwar.py).
IDIOMAS_EN_TENGWAR = {'sjn'}

APP = Path(__file__).resolve().parents[2]
LOCALE = APP / 'locale'
FUNCIONES = {'_', 'gettext', 'gettext_lazy', 'pgettext', 'pgettext_lazy'}
_LLAMADA = re.compile(
    r"\b(p?gettext)\(u?'((?:[^'\\]|\\.)*)'(?:,\s*u?'((?:[^'\\]|\\.)*)')?\)")


# Los {{ _("...") }} de las plantillas salen de templatize como _("...").
_GUION_BAJO = re.compile(r"""\b_\((?:"((?:[^"\\]|\\.)*)"|'((?:[^'\\]|\\.)*)')\)""")


def _textos_de_plantilla(ruta):
    codigo = templatize(ruta.read_text(encoding='utf-8'), origin=str(ruta))
    encontrados = []
    for m in _LLAMADA.finditer(codigo):
        funcion, primero, segundo = m.groups()
        if funcion == 'pgettext':
            encontrados.append((m.start(), ast.literal_eval("'" + primero + "'"),
                                ast.literal_eval("'" + segundo + "'")))
        else:
            encontrados.append((m.start(), None, ast.literal_eval("'" + primero + "'")))
    for m in _GUION_BAJO.finditer(codigo):
        doble, simple = m.groups()
        texto = ast.literal_eval('"' + doble + '"') if doble is not None else ast.literal_eval("'" + simple + "'")
        encontrados.append((m.start(), None, texto))
    for _posicion, contexto, texto in sorted(encontrados, key=lambda e: e[0]):
        yield contexto, texto


def _textos_de_python(ruta):
    arbol = ast.parse(ruta.read_text(encoding='utf-8'))
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, ast.Call):
            continue
        nombre = getattr(nodo.func, 'id', None) or getattr(nodo.func, 'attr', None)
        if nombre not in FUNCIONES or not nodo.args:
            continue
        argumentos = nodo.args
        if nombre.startswith('pgettext'):
            if (len(argumentos) >= 2 and all(isinstance(a, ast.Constant) and isinstance(a.value, str)
                                               for a in argumentos[:2])):
                yield argumentos[0].value, argumentos[1].value
        elif isinstance(argumentos[0], ast.Constant) and isinstance(argumentos[0].value, str):
            yield None, argumentos[0].value


def extraer_textos():
    """Lista (en orden de aparición) de (contexto, texto) a traducir."""
    vistos, orden = set(), []
    fuentes = sorted((APP / 'templates').rglob('*.html'))
    fuentes += sorted(p for p in APP.rglob('*.py')
                      if 'migrations' not in p.parts and 'management' not in p.parts
                      and not p.stem.startswith('test'))
    for ruta in fuentes:
        textos = _textos_de_plantilla(ruta) if ruta.suffix == '.html' else _textos_de_python(ruta)
        for clave in textos:
            if clave[1] and clave not in vistos:
                vistos.add(clave)
                orden.append(clave)
    return orden


# --- .po -------------------------------------------------------------------

def _escapar(texto):
    return (texto.replace('\\', '\\\\').replace('"', '\\"')
            .replace('\n', '\\n').replace('\t', '\\t'))


def _cadena_po(etiqueta, texto):
    if '\n' not in texto.rstrip('\n'):
        return '%s "%s"\n' % (etiqueta, _escapar(texto))
    trozos = texto.split('\n')
    lineas = ['%s ""\n' % etiqueta]
    for i, trozo in enumerate(trozos):
        fin = '\\n' if i < len(trozos) - 1 else ''
        if trozo or fin:
            lineas.append('"%s%s"\n' % (_escapar(trozo), fin))
    return ''.join(lineas)


def leer_po(ruta):
    """{(contexto, texto): traducción} de un .po (sin la cabecera)."""
    if not ruta.exists():
        return {}
    entradas = {}
    actual = {}
    campo = None

    def cerrar():
        if actual.get('msgid'):
            entradas[(actual.get('msgctxt'), actual['msgid'])] = actual.get('msgstr', '')

    for linea in ruta.read_text(encoding='utf-8').splitlines():
        linea = linea.strip()
        if not linea:
            cerrar()
            actual, campo = {}, None
            continue
        if linea.startswith('#'):
            continue
        m = re.match(r'^(msgctxt|msgid|msgstr)\s+(".*")$', linea)
        if m:
            campo = m.group(1)
            actual[campo] = ast.literal_eval(m.group(2))
        elif linea.startswith('"') and campo:
            actual[campo] += ast.literal_eval(linea)
    cerrar()
    return entradas


def escribir_po(ruta, idioma, textos, traducciones):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    nombre = dict(settings.LANGUAGES).get(idioma, idioma)
    partes = [
        '# Traduccion de La Botica: %s (%s).\n' % (nombre, idioma),
        '# Se genera con "python manage.py traducciones extraer";\n',
        '# las traducciones (msgstr) se escriben a mano.\n',
        'msgid ""\n',
        'msgstr ""\n',
        '"Content-Type: text/plain; charset=UTF-8\\n"\n',
        '"Language: %s\\n"\n' % idioma,
        '"Plural-Forms: nplurals=2; plural=(n != 1);\\n"\n',
        '\n',
    ]
    for contexto, texto in textos:
        if contexto:
            partes.append(_cadena_po('msgctxt', contexto))
        partes.append(_cadena_po('msgid', texto))
        partes.append(_cadena_po('msgstr', traducciones.get((contexto, texto), '')))
        partes.append('\n')
    usados = set(textos)
    for (contexto, texto), traduccion in traducciones.items():
        if (contexto, texto) not in usados and traduccion:
            partes.append('#~ msgid "%s"\n#~ msgstr "%s"\n\n' % (_escapar(texto), _escapar(traduccion)))
    ruta.write_text(''.join(partes), encoding='utf-8')


# --- .mo -------------------------------------------------------------------

def leer_extra(ruta_po):
    """Textos del propio Django que hay que traducir a mano.

    Django trae traducidos sus textos (etiquetas del login, reglas de la
    contraseña, nombres de los meses...) a casi todos los idiomas, pero no al
    élfico. Esos van en django_extra.json, al lado del .po:

        [{"msgid": "Password", "msgstr": "..."},
         {"msgid": "... %(n)d character.", "msgid_plural": "... characters.",
          "msgstr": ["singular", "plural"]}]

    Devuelve los pares tal como van en el .mo (los plurales, separados por
    un carácter nulo).
    """
    ruta = ruta_po.with_name('django_extra.json')
    if not ruta.exists():
        return {}
    pares = {}
    for entrada in json.loads(ruta.read_text(encoding='utf-8')):
        if 'msgid_plural' in entrada:
            pares[entrada['msgid'] + '\x00' + entrada['msgid_plural']] = '\x00'.join(entrada['msgstr'])
        else:
            pares[entrada['msgid']] = entrada['msgstr']
    return pares


def escribir_mo(ruta, idioma, traducciones, extra=None):
    """El formato binario de GNU gettext, como lo escribe msgfmt."""
    cabecera = ('Content-Type: text/plain; charset=UTF-8\nLanguage: %s\n'
                'Plural-Forms: nplurals=2; plural=(n != 1);\n' % idioma)
    pares = {'': cabecera}
    pares.update(extra or {})
    for (contexto, texto), traduccion in traducciones.items():
        if traduccion:
            clave = ('%s\x04%s' % (contexto, texto)) if contexto else texto
            pares[clave] = traduccion
    claves = sorted(pares, key=lambda k: k.encode('utf-8'))
    ids = [k.encode('utf-8') for k in claves]
    strs = [pares[k].encode('utf-8') for k in claves]
    n = len(claves)
    inicio_ids = 7 * 4
    inicio_strs = inicio_ids + n * 8
    datos = inicio_strs + n * 8
    tabla, cuerpo = [], b''
    for b in ids + strs:
        tabla.append((len(b), datos + len(cuerpo)))
        cuerpo += b + b'\0'
    salida = struct.pack('<Iiiiiii', 0x950412de, 0, n, inicio_ids, inicio_strs, 0, 0)
    for longitud, posicion in tabla:
        salida += struct.pack('<ii', longitud, posicion)
    ruta.write_bytes(salida + cuerpo)


def _po_de(idioma):
    return LOCALE / idioma / 'LC_MESSAGES' / 'django.po'


class Command(BaseCommand):
    help = 'Extrae, importa y compila las traducciones de la web (sin GNU gettext).'

    def add_arguments(self, parser):
        parser.add_argument('accion', choices=['extraer', 'compilar', 'importar', 'pendientes'])
        parser.add_argument('idioma', nargs='?')
        parser.add_argument('fichero', nargs='?')

    def handle(self, accion, idioma=None, fichero=None, **opciones):
        idiomas = [c for c, _ in settings.LANGUAGES if c != settings.LANGUAGE_CODE]
        if accion == 'extraer':
            textos = extraer_textos()
            for codigo in idiomas:
                ruta = _po_de(codigo)
                escribir_po(ruta, codigo, textos, leer_po(ruta))
                hechas = sum(1 for k, v in leer_po(ruta).items() if v)
                self.stdout.write('%s: %d textos, %d traducidos' % (codigo, len(textos), hechas))
        elif accion == 'compilar':
            for codigo in idiomas:
                ruta = _po_de(codigo)
                traducciones = leer_po(ruta)
                extra = leer_extra(ruta)
                if codigo in IDIOMAS_EN_TENGWAR:
                    # El élfico se escribe en letras latinas en el .po (así se
                    # puede editar) y se compila en tengwar (ver tengwar.py).
                    traducciones = {k: transcribir(v) for k, v in traducciones.items()}
                    extra = {k: '\x00'.join(transcribir(t) for t in v.split('\x00'))
                             for k, v in extra.items()}
                escribir_mo(ruta.with_suffix('.mo'), codigo, traducciones, extra)
                self.stdout.write('%s: %d traducciones compiladas%s'
                                  % (codigo, sum(1 for v in traducciones.values() if v),
                                     (' (+%d de Django)' % len(extra)) if extra else ''))
        elif accion == 'pendientes':
            # Los textos sin traducir de un idioma, como JSON para rellenar.
            codigo = idioma or 'en'
            traducciones = leer_po(_po_de(codigo))
            faltan = {t: '' for c, t in extraer_textos() if not traducciones.get((c, t))}
            salida = json.dumps(faltan, ensure_ascii=False, indent=1)
            if fichero:
                Path(fichero).write_text(salida, encoding='utf-8')
                self.stdout.write('%s: %d pendientes -> %s' % (codigo, len(faltan), fichero))
            else:
                self.stdout.write(salida)
        else:
            if idioma not in idiomas or not fichero:
                raise CommandError('Uso: traducciones importar <idioma> <fichero.json>')
            nuevas = json.loads(Path(fichero).read_text(encoding='utf-8'))
            ruta = _po_de(idioma)
            traducciones = leer_po(ruta)
            textos = extraer_textos()
            conocidos = {t: (c, t) for c, t in textos}
            puestas, sobran = 0, []
            for original, traduccion in nuevas.items():
                clave = conocidos.get(original)
                if clave is None:
                    sobran.append(original)
                    continue
                if traduccion:
                    traducciones[clave] = traduccion
                    puestas += 1
            escribir_po(ruta, idioma, textos, traducciones)
            self.stdout.write('%s: %d traducciones importadas' % (idioma, puestas))
            for texto in sobran[:20]:
                self.stdout.write(self.style.WARNING('  no se usa en la web: %r' % texto[:80]))
