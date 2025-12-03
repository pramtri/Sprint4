from django.http import JsonResponse
from django.views.decorators.http import require_GET
from .models import Product

@require_GET
def health_check(request):
    return JsonResponse({"status": "ok", "service": "inventario"})

@require_GET
def lista_productos(request):
    """
    Lista productos directamente desde Postgres.
    Útil para verificar que el 'data_seeder.py' funcionó.
    """
    productos = Product.objects.all()[:50] # Limitamos a 50 para no saturar
    data = []
    for p in productos:
        data.append({
            "id": p.id,
            "sku": p.sku,
            "nombre": p.name,
            "tipo": p.tipo,
            "precio": float(p.precio),
            "stock": p.stock
        })
    return JsonResponse({"count": len(data), "results": data})