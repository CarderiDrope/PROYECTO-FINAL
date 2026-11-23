"""Los paquetes de PA que enseña la tienda, ya comparados entre sí.

Vive en su propio fichero, como capitulos.py, biblioteca.py e inventario.py:
recibe datos y devuelve datos, sin tocar peticiones ni plantillas.

LA TIENDA ES UNA MAQUETA. Aquí no se cobra nada, no se apunta ninguna compra y
no hay forma de que un paquete acabe sumando PA a una cuenta. Lo único que hace
este módulo es preparar el catálogo para pintarlo: qué paquetes hay, a qué
precio y cuál sale más a cuenta.
"""

from .models import PaquetePA

# El icono de cada paquete, que crece con el paquete: botellas como la del
# logo (la del contador de PA), flores de lavanda y, en el más grande,
# destellos. (botellas, flores, destellos) por cantidad de PA; va por la
# cantidad y no por el nombre, que se puede cambiar desde el admin. Un paquete
# que no esté aquí enseña su hueco vacío.
ICONOS_POR_PAQUETE = {
    500: (1, 0, False),
    1200: (3, 0, False),
    3500: (1, 1, False),
    8000: (3, 2, False),
    12000: (3, 4, True),
}


def catalogo():
    """Los paquetes publicados, cada uno con su comparación con el resto.

    Añade a cada paquete dos cosas que no están en la base de datos porque
    dependen de los demás paquetes y cambiarían al añadir o quitar uno:

    - "pa_por_euro": cuántos PA da cada euro. Es la cifra que deja comparar
      paquetes de precios distintos.
    - "mejor_precio": si es el que más PA da por euro de todo el catálogo.
      Se calcula, no se marca a mano, para que no se quede desactualizado si
      algún día se tocan los precios desde el panel de administración.

    El campo "destacado" del modelo es otra cosa: ése sí se marca a mano y
    sirve para resaltar el paquete que interese vender, que no tiene por qué
    ser el más barato por punto.
    """
    paquetes = list(PaquetePA.objects.filter(publicado=True))
    if not paquetes:
        return []

    mejor = max(paquete.pa_por_euro for paquete in paquetes)

    filas = []
    for paquete in paquetes:
        filas.append({
            'nombre': paquete.traducido('nombre'),
            'descripcion': paquete.traducido('descripcion'),
            'icono': paquete.icono or '⚡',
            'cantidad_pa': paquete.cantidad_pa,
            'botellas': ICONOS_POR_PAQUETE.get(paquete.cantidad_pa, (0, 0, False))[0],
            'flores': ICONOS_POR_PAQUETE.get(paquete.cantidad_pa, (0, 0, False))[1],
            'destellos': ICONOS_POR_PAQUETE.get(paquete.cantidad_pa, (0, 0, False))[2],
            'precio': paquete.precio,
            'destacado': paquete.destacado,
            'pa_por_euro': paquete.pa_por_euro,
            # Con un solo paquete no hay nada que comparar, así que no se
            # corona a nadie: sería una medalla sin rival.
            'mejor_precio': len(paquetes) > 1 and paquete.pa_por_euro == mejor,
        })

    return filas
