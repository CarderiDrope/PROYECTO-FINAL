from django.shortcuts import render, redirect
from django.shortcuts import render
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required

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


