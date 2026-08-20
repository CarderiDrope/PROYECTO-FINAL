from django.shortcuts import render

def inicio_juego(request):
    return render(request, 'juego_app/index.html')

# Create your views here.
