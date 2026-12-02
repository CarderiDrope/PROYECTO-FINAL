# La Botica

Web hecha con **Django** que aloja y gestiona una **novela visual** propia, creada con **Ren'Py**. El jugador crea su cuenta, juega la historia por capítulos desde el navegador y, a medida que avanza, desbloquea contenido en la web: entradas de la biblioteca, objetos del inventario y el aprecio de los personajes.

Proyecto final del curso de **Programación en Python** de Tokio School (propuesta libre).

---

## Funcionalidades

- **Cuentas de usuario:** registro con comprobación de la contraseña en directo, inicio y cierre de sesión, cambio de contraseña y borrado de la cuenta.
- **Perfil:** nombre visible, foto de perfil (validada y reducida a 512 × 512 en el servidor), fecha de nacimiento con su signo del zodiaco, redes sociales y una lista de música propia (YouTube, SoundCloud o enlaces de audio).
- **El juego dentro de la web:** la novela visual se juega en la página **Jugar**. La partida se guarda automáticamente **en el servidor**, así que no se pierde al recargar, al cerrar el navegador ni al cambiar de ordenador.
- **Capítulos:** se desbloquean en orden al terminar el anterior. Los ya terminados se pueden volver a jugar.
- **Puntos de Acción (PA):** cada paso de la historia cuesta 1 PA. Las cuentas nuevas empiezan con 10 PA, y cada día hay un regalo de PA que se suma al saldo.
- **Biblioteca:** fichas de personajes, lugares y archivos que se descubren al jugar. Algunas tienen etapas que se van revelando poco a poco. Incluye el **Love-o-metro**, que refleja las decisiones tomadas con cada personaje.
- **Inventario:** los objetos que se consiguen y se usan durante la historia.
- **Tienda:** catálogo de paquetes de PA. Es una **maqueta**: no se cobra nada.
- **Capítulos actualizados:** si un capítulo cambia después de jugarlo, la web avisa al jugador y le compensa con PA por tener que rehacerlo.
- **Ocho idiomas:** español, inglés, francés, portugués, alemán, italiano, japonés y élfico sindarin (escrito en tengwar).
- **Modo día y noche,** música de fondo y páginas de error propias (404, 403, 500).
- **Panel de administración** para gestionar capítulos, objetos, entradas de la biblioteca, paquetes de PA y usuarios.

## Tecnologías

| Componente | Versión | Uso |
|---|---|---|
| Python | 3.12 o superior (desarrollado con 3.13) | Lenguaje principal |
| Django | 6.0.6 | Framework web |
| SQLite | Incluido en Python | Base de datos, en modo WAL |
| Pillow | 12.2.0 | Validación y procesado de las fotos de perfil |
| Ren'Py | 8.5 | Motor de la novela visual (ya compilada para web) |
| HTML, CSS y JavaScript | — | Plantillas, estilos y sincronización de la partida |

## Instalación

> Todos los comandos se ejecutan desde la carpeta del proyecto, la que contiene `manage.py`.

**1. Comprobar Python** (3.12 o superior):

```
python --version
```

**2. Crear y activar un entorno virtual:**

```
python -m venv venv
```

- Windows: `venv\Scripts\activate`
- macOS / Linux: `source venv/bin/activate`

**3. Instalar las dependencias:**

```
pip install django==6.0.6 pillow==12.2.0
```

**4. Preparar la base de datos.** El proyecto ya incluye `db.sqlite3` con el contenido; este comando solo comprueba que está al día:

```
python manage.py migrate
```

**5. Arrancar el servidor:**

```
python manage.py runserver
```

Después, abre en el navegador:

- Web: <http://127.0.0.1:8000/>
- Panel de administración: <http://127.0.0.1:8000/admin/>

Para crear un administrador nuevo: `python manage.py createsuperuser`.

No hay que editar ninguna configuración. La clave secreta se genera sola la primera vez y se guarda en `.clave_secreta`, que no se sube al repositorio. El modo depuración viene desactivado; se activa con la variable de entorno `BOTICA_DEBUG=1`.

## Pruebas

```
python manage.py test juego_app
```

Son 198 pruebas automáticas que cubren cuentas y seguridad, capítulos, guardado de la partida, inventario, biblioteca, PA y páginas de error. Durante la ejecución aparece el mensaje `RuntimeError: sin base de datos`: lo provoca a propósito una de las pruebas y no es un fallo.

## Estructura del proyecto

```
PROYECTO FINAL/
├── core_web/              Configuración de Django (settings, urls)
├── juego_app/             La aplicación web
│   ├── models.py          Modelos de datos
│   ├── views.py           Vistas
│   ├── forms.py           Formularios y validación
│   ├── capitulos.py       Desbloqueo de capítulos
│   ├── puntos_accion.py   PA y regalo diario
│   ├── biblioteca.py      Entradas descubiertas y Love-o-metro
│   ├── inventario.py      Objetos del jugador
│   ├── tienda.py          Catálogo de paquetes de PA
│   ├── errores.py         Páginas de error
│   ├── tests.py           Pruebas automáticas
│   ├── templates/         Plantillas HTML
│   ├── static/            CSS, JavaScript, imágenes y el juego compilado
│   └── locale/            Traducciones
├── TFG_Videojuego/        Código fuente de la novela visual (Ren'Py)
├── media/                 Fotos de perfil y partidas guardadas
├── db.sqlite3             Base de datos
└── manage.py
```

## Comandos útiles

| Comando | Para qué sirve |
|---|---|
| `python manage.py traducciones extraer` | Busca los textos nuevos que hay que traducir |
| `python manage.py traducciones compilar` | Compila las traducciones para que Django las use |

Este comando hace lo mismo que `makemessages` y `compilemessages` de Django, pero sin necesitar GNU gettext, que no viene instalado en Windows.
