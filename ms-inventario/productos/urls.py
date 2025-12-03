from django.urls import path
from .views import health_check, lista_productos

urlpatterns = [
    path('health-check/', health_check),
    path('productos/', lista_productos),
]