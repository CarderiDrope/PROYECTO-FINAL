## El japonés necesita una fuente con kanji y kana: la DejaVuSans del resto
## de idiomas no los tiene y saldrían cuadraditos. Source Han Sans Lite (de
## Adobe y Google, licencia SIL Open Font License) es la que trae el propio
## SDK de Ren'Py para esto mismo; está copiada en game/fonts/.
##
## Ren'Py ejecuta este bloque al cambiar al japonés y vuelve a montar los
## estilos de la interfaz con estas fuentes.

translate japanese python:
    gui.text_font = "fonts/SourceHanSansLite.ttf"
    gui.name_text_font = "fonts/SourceHanSansLite.ttf"
    gui.interface_text_font = "fonts/SourceHanSansLite.ttf"
    gui.button_text_font = "fonts/SourceHanSansLite.ttf"
    gui.choice_button_text_font = "fonts/SourceHanSansLite.ttf"
