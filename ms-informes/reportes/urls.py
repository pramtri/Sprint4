from django.urls import path
from .views import health_check, top_vendidos, actualizar_contador_venta

urlpatterns = [
    # Health check para el balanceador de carga
    path('health-check/', health_check, name='health_check'),
    
    # Endpoint de LECTURA (ASR < 800ms)
    path('api/informes/top-vendidos/', top_vendidos, name='top_vendidos'),
    
    # Endpoint de ESCRITURA (Triggered by ms-pedidos)
    path('api/informes/actualizar-venta/', actualizar_contador_venta, name='actualizar_venta'),
]