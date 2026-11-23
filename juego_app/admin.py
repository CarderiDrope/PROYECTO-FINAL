from django.contrib import admin
from django.utils.html import format_html

from .models import (Capitulo, CapituloCompletado, DecisionAprecio,
                     EntradaBiblioteca,
                     EntradaDescubierta, EtapaDescubierta, EtapaEntrada,
                     Noticia, Objeto, ObjetoDeUsuario, PaquetePA,
                     PartidaLibre, PartidaUsuario, PerfilUsuario,
                     PuntosAccion, RedSocial)


@admin.register(PartidaUsuario)
class PartidaUsuarioAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'version', 'num_archivos', 'tamano_bytes',
                    'ultima_actualizacion')
    list_filter = ('ultima_actualizacion',)
    search_fields = ('usuario__username', 'usuario__email')
    readonly_fields = ('version', 'num_archivos', 'tamano_bytes',
                       'ultima_actualizacion')
    actions = ('reiniciar_progreso',)

    @admin.action(description='Reiniciar el progreso de las partidas elegidas')
    def reiniciar_progreso(self, request, queryset):
        for partida in queryset:
            partida.borrar_progreso()
        self.message_user(
            request, f'Se ha reiniciado el progreso de {queryset.count()} partida(s).'
        )


@admin.register(Capitulo)
class CapituloAdmin(admin.ModelAdmin):
    list_display = ('numero', 'titulo', 'descripcion', 'etiqueta_renpy',
                    'publicado')
    list_editable = ('publicado',)
    ordering = ('numero',)


@admin.register(CapituloCompletado)
class CapituloCompletadoAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'capitulo', 'completado_en')
    list_filter = ('capitulo',)
    search_fields = ('usuario__username',)


@admin.register(Noticia)
class NoticiaAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'fecha', 'publicada', 'destacada')
    list_editable = ('publicada', 'destacada')
    list_filter = ('publicada', 'destacada')
    search_fields = ('titulo', 'cuerpo')
    date_hierarchy = 'fecha'


class RedSocialInline(admin.TabularInline):
    """Las redes se editan dentro del perfil, que es de donde cuelgan."""

    model = RedSocial
    extra = 0


@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'miniatura', 'nombre_visible',
                    'fecha_nacimiento', 'signo_legible', 'actualizado_en')
    search_fields = ('usuario__username', 'nombre_visible')
    readonly_fields = ('actualizado_en',)
    inlines = (RedSocialInline,)

    @admin.display(description='signo')
    def signo_legible(self, perfil):
        """El signo no es una columna de la tabla, así que se pinta a mano."""
        signo = perfil.signo
        return f"{signo['simbolo']} {signo['nombre']}" if signo else '—'

    @admin.display(description='foto')
    def miniatura(self, perfil):
        """La foto en pequeño, para reconocer la cuenta de un vistazo."""
        if not perfil.foto:
            return '—'
        return format_html(
            '<img src="{}" style="width:34px;height:34px;border-radius:50%;'
            'object-fit:cover;">', perfil.foto.url
        )


class EtapaEntradaInline(admin.StackedInline):
    """Las actualizaciones de una ficha, dentro de la propia ficha."""
    model = EtapaEntrada
    extra = 0
    fields = ('clave', 'capitulo', 'orden', 'nombre', 'descripcion')


@admin.register(EntradaBiblioteca)
class EntradaBibliotecaAdmin(admin.ModelAdmin):
    inlines = (EtapaEntradaInline,)
    list_display = ('nombre', 'categoria', 'capitulo', 'clave', 'orden',
                    'publicada')
    list_editable = ('orden', 'publicada')
    list_filter = ('categoria', 'capitulo', 'publicada')
    search_fields = ('nombre', 'clave', 'descripcion')
    ordering = ('categoria', 'orden', 'nombre')


@admin.register(EntradaDescubierta)
class EntradaDescubiertaAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'entrada', 'descubierta_en')
    list_filter = ('entrada__categoria', 'entrada')
    search_fields = ('usuario__username', 'entrada__nombre')
    readonly_fields = ('descubierta_en',)


@admin.register(DecisionAprecio)
class DecisionAprecioAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'personaje', 'decision', 'puntos', 'capitulo', 'tomada_en')
    list_filter = ('personaje', 'capitulo')
    search_fields = ('usuario__username', 'personaje', 'decision')


@admin.register(EtapaDescubierta)
class EtapaDescubiertaAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'etapa', 'descubierta_en')
    list_filter = ('etapa__capitulo',)
    search_fields = ('usuario__username', 'etapa__clave', 'etapa__entrada__nombre')
    readonly_fields = ('descubierta_en',)


@admin.register(Objeto)
class ObjetoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'clave', 'capitulo_obtencion', 'capitulo_uso',
                    'orden', 'publicado')
    list_editable = ('orden', 'publicado')
    list_filter = ('capitulo_obtencion', 'publicado')
    search_fields = ('nombre', 'clave', 'descripcion')
    prepopulated_fields = {'clave': ('nombre',)}


@admin.register(ObjetoDeUsuario)
class ObjetoDeUsuarioAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'objeto', 'usado', 'obtenido_en', 'usado_en')
    list_filter = ('usado', 'objeto')
    search_fields = ('usuario__username', 'objeto__nombre')
    readonly_fields = ('obtenido_en', 'usado_en')
    actions = ('devolver_al_inventario',)

    @admin.action(description='Devolver al inventario (deshacer el uso)')
    def devolver_al_inventario(self, request, queryset):
        """Escotilla de emergencia por si algo se gasta cuando no debía.

        No crea filas nuevas ni duplica nada: sólo quita la marca de usado de
        objetos que la cuenta ya tenía.
        """
        cambiados = queryset.filter(usado=True).update(usado=False, usado_en=None)
        self.message_user(
            request, f'Se han devuelto {cambiados} objeto(s) al inventario.'
        )


@admin.register(PuntosAccion)
class PuntosAccionAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'saldo', 'ultima_recarga', 'total_recargado',
                    'total_gastado')
    list_editable = ('saldo',)
    list_filter = ('ultima_recarga',)
    search_fields = ('usuario__username',)
    readonly_fields = ('total_recargado', 'total_gastado')


@admin.register(PaquetePA)
class PaquetePAAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'cantidad_pa', 'precio', 'pa_por_euro',
                    'destacado', 'orden', 'publicado')
    list_editable = ('precio', 'destacado', 'orden', 'publicado')
    search_fields = ('nombre', 'descripcion')
    ordering = ('orden', 'precio')

    @admin.display(description='PA por euro')
    def pa_por_euro(self, paquete):
        """Se calcula al vuelo: no es una columna de la tabla."""
        return paquete.pa_por_euro


@admin.register(PartidaLibre)
class PartidaLibreAdmin(admin.ModelAdmin):
    """Las relecturas en marcha.

    Sólo para mirar: son borradores que el jugador abre y cierra desde la web,
    y no hay nada que configurar aquí. Borrar una fila equivale a descartarla.
    """

    list_display = ('usuario', 'capitulo', 'num_archivos', 'tamano_bytes',
                    'ultima_actualizacion')
    list_filter = ('capitulo',)
    search_fields = ('usuario__username',)
    readonly_fields = ('version', 'num_archivos', 'tamano_bytes',
                       'ultima_actualizacion')
