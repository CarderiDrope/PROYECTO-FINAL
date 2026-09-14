from django.shortcuts import render, redirect
from django.shortcuts import render
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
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
@csrf_exempt
@login_required
def guardar_partida(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            checkpoint_val = data.get('checkpoint', 'inicio')
            
            partida, created = PartidaUsuario.objects.get_or_create(usuario=request.user)
            partida.checkpoint = checkpoint_val
            partida.save()
            
            return JsonResponse({'status': 'success', 'checkpoint': checkpoint_val})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Método no válido'}, status=400)

@login_required
def cargar_partida(request):
    # Buscamos la partida, si no existe, devolvemos el inicio por defecto (sin dar 404)
    partida, created = PartidaUsuario.objects.get_or_create(usuario=request.user, defaults={'checkpoint': 'inicio'})
    return JsonResponse({'checkpoint': partida.checkpoint})