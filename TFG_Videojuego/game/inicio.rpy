label inicio:
    
    scene bg wallpaper
    #show ethan neutral

    "Hola, ¡bienvenido a mi TFG!¿Esta es tu primera vez aquí?"

    menu:
        "Sí, no tengo ni idea de que voy a encontrarme (INICIAR TUTORIAL)":
            "No pasa nada. ¡Ahora mismo te explico de qué va todo!"
            # Guardamos la variable persistent para que la próxima vez el navegador la recuerde sola
            jump end
        "No, ya he estado aquí antes (SALTAR TUTORIAL)":
            "Wow... no pensé que mi trabajo fuese tan interesante. ¡Gracias por volver!"
            jump end
    
    
label end:
    "Gracias por jugar"
    jump start
    #jump dia_1