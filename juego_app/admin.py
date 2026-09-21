from django.contrib import admin

from .models import Capitulo, CapituloCompletado, Noticia, PartidaUsuario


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
