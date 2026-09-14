init python:
    def autoguardado_automatico(event, **kwargs):
        # Cada vez que Ren'Py avanza una fase de interacción o diálogo principal
        if event == "show": 
            # O puedes usar una lógica para que guarde de forma silenciosa
            try:
                renpy.save("auto-1", extra_info="Autoguardado automático TFG")
            except:
                pass # Evita que pete si el motor está ocupado en transiciones críticas

    # Registramos la función para que escuche los eventos del juego de forma global
    config.overlay_screens.append(autoguardado_automatico) # O usar un callback de etiqueta

# Esto intercepta el menú principal y lo salta directamente al inicio del juego
label main_menu:
    jump start

label start:

    jump inicio

    return
