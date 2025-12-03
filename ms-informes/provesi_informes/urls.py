from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    # Incluimos las URLs de la aplicación de reportes
    path('', include('reportes.urls')),
]