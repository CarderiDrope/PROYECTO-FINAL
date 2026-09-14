# Esto intercepta el menú principal y lo salta directamente al inicio del juego
label main_menu:
    jump start

label start:
    python:
        # En Ren'Py web, las variables persistent SÍ persisten entre recargas de página 
        # porque el motor mapea el directorio de saves al almacenamiento del navegador.
        try:
            # Asignamos un valor por defecto si no existe
            if getattr(persistent, 'fase_juego', 0) > 0:
                debe_avanzar = True
            else:
                debe_avanzar = False
        except:
            debe_avanzar = False

    if debe_avanzar:
        jump end
    else:
        jump inicio