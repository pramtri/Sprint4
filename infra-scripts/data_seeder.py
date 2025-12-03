import os
import psycopg2
from pymongo import MongoClient, ASCENDING, DESCENDING
from faker import Faker
import random
from datetime import datetime, timedelta
import time

# --- CONFIGURACIÓN (EDITAR ESTO) ---
# IP Privada de la instancia db-postgres-inventario
PG_HOST = os.environ.get("DB_HOST", "localhost")
PG_DB = "inventario_db"
PG_USER = "postgres"
PG_PASS = "admin123"

# IP Privada de la instancia db-mongo-informes
MONGO_HOST = os.environ.get("MONGO_HOST", "localhost")
MONGO_PORT = 27017
MONGO_DB = "informes_db"
MONGO_USER = "usuario"
MONGO_PASS = "password"

# Configuración de Volumen
NUM_PRODUCTOS = 2000
NUM_ORDENES = 50000 # Simula carga histórica de 2 años

fake = Faker()

def get_pg_connection():
    return psycopg2.connect(
        host=PG_HOST,
        database=PG_DB,
        user=PG_USER,
        password=PG_PASS
    )

def get_mongo_collection():
    uri = f"mongodb://{MONGO_USER}:{MONGO_PASS}@{MONGO_HOST}:{MONGO_PORT}/"
    client = MongoClient(uri)
    db = client[MONGO_DB]
    return db["productos_top"]

def seed_postgres():
    print(f"--- 1. Conectando a PostgreSQL ({PG_HOST})... ---")
    conn = get_pg_connection()
    cur = conn.cursor()

    # Limpiar datos anteriores (Orden importa por claves foráneas)
    print("Limpiando tablas antiguas...")
    # Nota: Asumimos que las tablas ya fueron creadas por Django/Spring.
    # Si no, este script fallará. Asegúrate de correr los microservicios una vez primero.
    cur.execute("TRUNCATE TABLE pedidos_orden, productos_product RESTART IDENTITY CASCADE;")

    # 1. Generar Productos
    print(f"Generando {NUM_PRODUCTOS} productos...")
    tipos = ['EPP', 'Dotacion', 'Seguridad', 'Calzado', 'Altura', 'Senalizacion']
    productos_data = []
    
    # Cache para el paso de Mongo
    mongo_ref_data = {} 

    for _ in range(NUM_PRODUCTOS):
        sku = fake.ean13()
        nombre = fake.sentence(nb_words=3).replace(".", "")
        tipo = random.choice(tipos)
        precio = round(random.uniform(10.0, 500.0), 2)
        stock = random.randint(0, 1000)
        ubicacion = f"{random.choice(['A','B','C'])}-{random.randint(1,100)}"
        referencia = fake.bothify(text='REF-####-??')
        warehouse_id = 1 # Asumimos que existe al menos una bodega, si no, crearla manual o script

        # Query asumiendo la estructura de tabla que crea Django (app 'productos', modelo 'Product')
        # Ajusta los nombres de columnas si Django creó algo diferente (mira pgAdmin o dbshell)
        cur.execute("""
            INSERT INTO productos_product (sku, name, tipo, precio, stock, location, referencia, warehouse_id, updated_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW())
            RETURNING id;
        """, (sku, nombre, tipo, precio, stock, ubicacion, referencia, warehouse_id))
        
        p_id = cur.fetchone()[0]
        
        # Guardamos en memoria para usar en Mongo luego sin re-consultar SQL
        mongo_ref_data[p_id] = {
            "postgres_id": p_id,
            "sku": sku,
            "nombre": nombre,
            "tipo": tipo,
            "precio": precio,
            "referencia": referencia
        }

    # 2. Generar Órdenes Históricas
    print(f"Generando {NUM_ORDENES} órdenes históricas (Simulación 2 años)...")
    
    # Diccionario para contar ventas totales por producto (Simulación del cálculo histórico)
    # Key: product_id, Value: total_qty
    sales_aggregator = {pid: 0 for pid in mongo_ref_data.keys()}
    product_ids = list(mongo_ref_data.keys())
    
    batch_orders = []
    batch_size = 1000
    
    for i in range(NUM_ORDENES):
        pid = random.choice(product_ids)
        qty = random.randint(1, 20) # Cantidad comprada
        # Fecha aleatoria en los últimos 730 días (2 años)
        fecha = fake.date_time_between(start_date='-2y', end_date='now')
        
        # Tabla pedidos_orden (Estructura de SpringBoot o Django)
        # Ajustar nombres de columnas según tu schema real
        batch_orders.append((pid, qty, "PROCESSED", fecha))
        
        # Sumamos al agregador para Mongo
        sales_aggregator[pid] += qty

        if len(batch_orders) >= batch_size:
            cur.executemany("""
                INSERT INTO pedidos_orden (product_id, quantity, status, created_at)
                VALUES (%s, %s, %s, %s)
            """, batch_orders)
            batch_orders = []
            print(f"Insertadas {i} órdenes...", end='\r')

    if batch_orders:
        cur.executemany("""
            INSERT INTO pedidos_orden (product_id, quantity, status, created_at)
            VALUES (%s, %s, %s, %s)
        """, batch_orders)

    conn.commit()
    cur.close()
    conn.close()
    print("\nPostgreSQL poblado exitosamente.")
    return sales_aggregator, mongo_ref_data

def seed_mongo(sales_data, product_info):
    print(f"--- 2. Conectando a MongoDB ({MONGO_HOST})... ---")
    collection = get_mongo_collection()
    
    print("Limpiando colección 'productos_top'...")
    collection.delete_many({})

    print("Preparando documentos pre-calculados (Computed Pattern)...")
    mongo_docs = []

    for pid, total_qty in sales_data.items():
        # Obtenemos la info base del producto
        info = product_info[pid]
        
        # Creamos el documento optimizado para lectura
        doc = {
            "postgres_id": info['postgres_id'],
            "sku": info['sku'],
            "nombre": info['nombre'],
            "tipo": info['tipo'],
            "precio": float(info['precio']), # Mongo requiere float nativo
            "referencia": info['referencia'],
            "total_vendidos_2_anios": total_qty, # <--- EL DATO CLAVE
            "last_updated": datetime.utcnow()
        }
        mongo_docs.append(doc)

    if mongo_docs:
        print(f"Insertando {len(mongo_docs)} documentos en Mongo...")
        collection.insert_many(mongo_docs)
    
    print("Creando índices para soportar latencia < 800ms...")
    # Índice descendente para el TOP ventas (Crítico)
    collection.create_index([("total_vendidos_2_anios", DESCENDING)])
    # Índice para el filtro de tipo
    collection.create_index([("tipo", ASCENDING)])
    # Índice para el filtro de precio
    collection.create_index([("precio", ASCENDING)])
    
    print("MongoDB configurado exitosamente.")

if __name__ == "__main__":
    try:
        start_time = time.time()
        
        # 1. Poblar SQL y obtener los agregados en memoria
        sales_totals, prod_details = seed_postgres()
        
        # 2. Poblar Mongo con los datos 'ya calculados'
        seed_mongo(sales_totals, prod_details)
        
        elapsed = round(time.time() - start_time, 2)
        print(f"\n--- POBLADO COMPLETO EN {elapsed} SEGUNDOS ---")
        print("Ahora puedes ejecutar las pruebas de JMeter.")
        
    except Exception as e:
        print(f"\nERROR CRÍTICO: {e}")
        print("Sugerencia: Revisa que las IPs sean correctas y los Security Groups permitan tráfico en 5432 y 27017.")