# El élfico se escribe en tengwar, el alfabeto élfico de Tolkien (las
# traducciones de tl/sindarin ya vienen transcritas). Las letras élficas las
# dibuja Alcarin Tengwar (licencia SIL OFL, en fonts/); lo que sigue en letras
# latinas (el nombre del jugador, números, PA...) sale con la fuente de siempre.

translate sindarin python:
    _fuente_tengwar = FontGroup().add("fonts/AlcarinTengwar-Regular.ttf", 0xE000, 0xE0FF).add("DejaVuSans.ttf", None, None)
    gui.text_font = _fuente_tengwar
    gui.name_text_font = _fuente_tengwar
    gui.interface_text_font = _fuente_tengwar
    gui.button_text_font = _fuente_tengwar
    gui.choice_button_text_font = _fuente_tengwar
