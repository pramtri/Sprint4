from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from pymongo import MongoClient
import json
import time

# --- SINGLETON PARA CONEXIÓN MONGO ---
# Mantiene la conexión abierta para no perder tiempo en handshake en cada petición
_mongo_client = None

def get_db():
    global _mongo_client
    if _mongo_client is None:
        # Construimos URI: mongodb://user:pass@host:port/
        uri = f"mongodb://{settings.MONGO_CONFIG['USER']}:{settings.MONGO_CONFIG['PASSWORD']}@{settings.MONGO_CONFIG['HOST']}:{settings.MONGO_CONFIG['PORT']}/"
        # Timeout bajo de conexión para fallar rápido si hay error de red
        _mongo_client = MongoClient(uri, serverSelectionTimeoutMS=2000)
    return _mongo_client[settings.MONGO_CONFIG['DB_NAME']]

@require_GET
def health_check(request):
    """Verifica que el servicio y la DB estén vivos."""
    try:
        db = get_db()
        db.command('ping')
        return JsonResponse({"status": "ok", "db": "connected"})
    except Exception as e:
        return JsonResponse({"status": "error", "db": str(e)}, status=500)

# --- ASR: CONSULTA TOP 15 (< 800ms) ---
@require_GET
def top_vendidos(request):
    """
    Obtiene los 15 productos más vendidos.
    Estrategia: Computed Pattern.
    Los datos YA están calculados en 'total_vendidos_2_anios'.
    La consulta es una lectura directa con ordenamiento indexado.
    """
    start_time = time.time()
    
    # 1. Obtener filtros de la URL (Query Params)
    tipo_filtro = request.GET.get('tipo')
    min_price = request.GET.get('min_price')
    
    # 2. Construir Query de Mongo
    query = {}
    if tipo_filtro:
        query['tipo'] = tipo_filtro
    if min_price:
        try:
            query['precio'] = {'$gte': float(min_price)}
        except ValueError:
            pass # Ignorar filtro si no es número

    try:
        db = get_db()
        collection = db['productos_top']

        # 3. Ejecutar Consulta Optimizada
        # sort(-1) usa el índice descendente.
        # limit(15) restringe el tamaño de respuesta.
        cursor = collection.find(query, {'_id': 0}).sort('total_vendidos_2_anios', -1).limit(15)
        
        resultados = list(cursor)
        
        # Calcular latencia interna
        total_time_ms = (time.time() - start_time) * 1000
        
        return JsonResponse({
            "meta": {
                "time_ms": round(total_time_ms, 2),
                "count": len(resultados),
                "filters_applied": query
            },
            "data": resultados
        })

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

# --- COMPUTED PATTERN TRIGGER ---
@csrf_exempt  # Necesario porque la petición viene de otro servicio (ms-pedidos), no de un navegador con cookie
@require_POST
def actualizar_contador_venta(request):
    """
    Endpoint interno llamado por ms-pedidos cada vez que hay una venta.
    Realiza un incremento atómico ($inc) en MongoDB.
    """
    try:
        # 1. Parsear datos
        data = json.loads(request.body)
        producto_id = data.get('postgres_id') # ID numérico original de Postgres
        cantidad = data.get('cantidad', 1)

        if not producto_id:
            return HttpResponseBadRequest("Falta el campo 'postgres_id'")

        db = get_db()
        collection = db['productos_top']

        # 2. Actualización Atómica
        # No leemos el documento. Simplemente le decimos a la base de datos:
        # "Encuentra este ID y súmale X al contador". Es O(1).
        result = collection.update_one(
            {'postgres_id': producto_id},
            {
                '$inc': {'total_vendidos_2_anios': cantidad}, 
                '$set': {'last_updated': time.time()}
            }
        )

        if result.matched_count == 0:
            # Caso borde: Se vendió algo que no estaba en el reporte histórico.
            # En un sistema real, aquí podríamos insertar el documento nuevo.
            return JsonResponse({"status": "warning", "message": "Producto no encontrado en Mongo para actualizar"}, status=404)

        return JsonResponse({
            "status": "success", 
            "message": "Contador actualizado", 
            "incremented_by": cantidad
        })

    except json.JSONDecodeError:
        return HttpResponseBadRequest("JSON Inválido")
    except Exception as e:
        return JsonResponse({"status": "error", "message": str(e)}, status=500)