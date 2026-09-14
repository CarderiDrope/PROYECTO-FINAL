from django.shortcuts import render, redirect
from django.shortcuts import render
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from .models import PartidaUsuario

@login_required(login_url='/accounts/login/')
def inicio_juego(request):
    return render(request, 'juego_app/index.html')

def registro_usuario(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save() #guardamos al usuario en la base de datos
            return redirect('login')#redirige a la pestaña de login, para iniciar sesión
        
    else: 
        form = UserCreationForm()
    
    return render(request, 'juego_app/registro.html', {'form': form})

#Vista para recibir la partida desde el navegador (guardado automático)
@csrf_exempt #desactivamos el token CSRF para facilitar la petición de POST desde JS
@login_required
def guardar_partida(request):
    if request.method == 'POST' and request.FILES.get('archivo_save'):
        archivo = request.FILES['archivo_save']
        
        #Buscamos creamos el registro de partida para el usuario:
        partida, created = PartidaUsuario.objects.get_or_create(usuario=request.user)

        #Guardamos el archivo binario
        partida.archivo_guardado = archivo
        partida.save()
        
        return JsonResponse({'status': 'success', 'message': 'Partida guardada correctamente en el servidor.'})
    return JsonResponse({'status': 'error', 'message': 'Método no válido o archivo no encontrado'}, status=400)

#Vista para descargar la partida cuando el usuario entra en el juego (cargado automático):
@login_required
def cargar_partida(request):
    try:
        partida = PartidaUsuario.objects.get(usuario=request.user)
        if partida.archivo_guardado:
            #Devolvemos el archivo para que el navegador lo lea
            return HttpResponse(partida.archivo_guardado.read(), content_type='application/octet-stream')
    except PartidaUsuario.DoesNotExist:
        pass
    return HttpResponse(status=404)  #Si no hay partida previa aun