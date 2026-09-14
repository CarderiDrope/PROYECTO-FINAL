from django.shortcuts import render, redirect
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse, HttpResponseNotFound
from django.views.decorators.csrf import csrf_exempt
from .models import PartidaUsuario

@login_required(login_url='/accounts/login/')
def inicio_juego(request):
    return render(request, 'juego_app/index.html')

def registro_usuario(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save() # Guardamos al usuario en la base de datos
            return redirect('login') # Redirige a la pestaña de login
    else: 
        form = UserCreationForm()
    
    return render(request, 'juego_app/registro.html', {'form': form})

# Vista para recibir el archivo binario del autosave desde el navegador
@csrf_exempt
@login_required
def guardar_partida(request):
    if request.method == 'POST':
        try:
            # Capturamos el archivo binario enviado por FormData ('save_file')
            archivo_save = request.FILES.get('save_file')
            
            if not archivo_save:
                return JsonResponse({'status': 'error', 'message': 'No se ha enviado ningún archivo'}, status=400)
            
            # Obtenemos o creamos el registro del usuario
            partida, created = PartidaUsuario.objects.get_or_create(usuario=request.user)
            
            # Guardamos el archivo binario en el campo correspondiente del modelo
            partida.archivo_save.save('auto-1.save', archivo_save, save=True)
            
            return JsonResponse({'status': 'success', 'message': 'Autosave guardado correctamente'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
            
    return JsonResponse({'status': 'error', 'message': 'Método no válido'}, status=400)

# Vista para servir el archivo binario de vuelta al navegador al arrancar
@login_required
def cargar_partida(request):
    try:
        # Buscamos si el usuario ya tiene un registro de partida
        partida = PartidaUsuario.objects.filter(usuario=request.user).first()
        
        # Comprobamos si la partida existe y si tiene un archivo guardado
        if partida and hasattr(partida, 'archivo_save') and partida.archivo_save:
            try:
                # Intentamos leer el archivo binario
                archivo_bytes = partida.archivo_save.read()
                if archivo_bytes:
                    return HttpResponse(archivo_bytes, content_type='application/octet-stream')
            except Exception:
                pass # Si el fichero físico no está en disco, pasa a modo vacío
        
        # Si no hay partida o archivo, devolvemos un 404 limpio para que el JS sepa que empieza de cero
        return HttpResponseNotFound('No hay partida previa')
    except Exception as e:
        # Si hay cualquier error de base de datos, devolvemos 404 en lugar de un error 500 para no romper la consola
        return HttpResponseNotFound('Error al cargar partida')