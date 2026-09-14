init python:
    import urllib.request
    import json

    if persistent.current_step is None:
        persistent.current_step = 0

    def auto_sincronizar():
        persistent.current_step += 1
        try:
            # ¡URL absoluta obligatoria para que el navegador/WASM llegue a Django!
            url = "http://127.0.0.1:8000/api/guardar/"
            
            payload = json.dumps({"checkpoint": "paso_" + str(persistent.current_step)}).encode('utf-8')
            req = urllib.request.Request(
                url, 
                data=payload, 
                headers={'Content-Type': 'application/json'}
            )
            urllib.request.urlopen(req)
        except Exception as e:
            pass

    config.start_interact_callbacks.append(auto_sincronizar)

# Esto intercepta el menú principal y lo salta directamente al inicio del juego
label main_menu:
    jump start

label start:

    jump inicio

    return
