from django.db import models

class Warehouse(models.Model):
    code = models.CharField(max_length=16, unique=True)
    
    def __str__(self):
        return self.code

class Product(models.Model):
    # SKU único e indexado para búsquedas rápidas
    sku = models.CharField(max_length=32, unique=True, db_index=True)
    nombre = models.CharField(max_length=200)
    stock = models.IntegerField(default=0)
    # Ubicación física (pasillo/estante)
    ubicacion = models.CharField(max_length=64, blank=True)
    # Campos adicionales para soportar el ASR (Tipo, Precio, Referencia)
    tipo = models.CharField(max_length=50, default='General')
    precio = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    referencia = models.CharField(max_length=100, blank=True, null=True)
    
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name="products")
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.sku} - {self.nombre}"