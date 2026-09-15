from django.contrib import admin

from .models import PartidaUsuario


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
