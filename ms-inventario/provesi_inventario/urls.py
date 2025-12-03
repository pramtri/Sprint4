from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    # Incluimos las URLs de la aplicación productos
    path('api/inventario/', include('productos.urls')),
]