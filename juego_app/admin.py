from django.contrib import admin
from django.utils.html import format_html

from .models import (Capitulo, CapituloCompletado, EntradaBiblioteca,
                     Noticia, PartidaUsuario, PerfilUsuario, RedSocial)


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
    list_display = ('numero', 'titulo', 'etiqueta_renpy', 'publicado')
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


@admin.register(EntradaBiblioteca)
class EntradaBibliotecaAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'categoria', 'capitulo', 'orden', 'publicada')
    list_editable = ('orden', 'publicada')
    list_filter = ('categoria', 'capitulo', 'publicada')
    search_fields = ('nombre', 'descripcion')
    ordering = ('categoria', 'orden', 'nombre')
