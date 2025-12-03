package main.java.com.provesi.pedidos.controller;

import com.provesi.pedidos.dto.OrderRequest;
import com.provesi.pedidos.model.Order;
import com.provesi.pedidos.repository.OrderRepository;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.client.RestTemplate;

import java.util.HashMap;
import java.util.Map;

@RestController
@RequestMapping("/api/pedidos")
@CrossOrigin(origins = "*") // Permitir llamadas desde Kong/Frontend
public class OrderController {

    @Autowired
    private OrderRepository orderRepository;

    @Autowired
    private RestTemplate restTemplate;

    // Leemos la URL de application.properties
    @Value("${app.ms-informes.url}")
    private String msInformesUrl;

    @GetMapping("/health-check")
    public ResponseEntity<String> healthCheck() {
        return ResponseEntity.ok("Service Pedidos (SpringBoot) is UP");
    }

    @PostMapping("/crear")
    public ResponseEntity<?> createOrder(@RequestBody OrderRequest request) {
        if (request.getProduct_id() == null) {
            return ResponseEntity.badRequest().body("Falta product_id");
        }

        // 1. Persistencia Transaccional (PostgreSQL)
        Order order = new Order();
        order.setProductId(request.getProduct_id());
        order.setQuantity(request.getCantidad() != null ? request.getCantidad() : 1);
        order.setStatus("CREATED");
        
        Order savedOrder = orderRepository.save(order);

        // 2. TRIGGER COMPUTED PATTERN (Llamada HTTP a ms-informes)
        // Notificamos a Django para que actualice MongoDB
        String syncStatus = "success";
        try {
            // Preparamos el payload que Django espera: {"postgres_id": X, "cantidad": Y}
            Map<String, Object> payload = new HashMap<>();
            payload.put("postgres_id", request.getProduct_id());
            payload.put("cantidad", request.getCantidad() != null ? request.getCantidad() : 1);

            restTemplate.postForEntity(msInformesUrl, payload, String.class);
            
        } catch (Exception e) {
            // En caso de fallo de red con Informes, no revertimos la venta, 
            // pero logueamos el error (Consistencia Eventual)
            System.err.println("Error actualizando contador en ms-informes: " + e.getMessage());
            syncStatus = "failed_sync";
        }

        Map<String, Object> response = new HashMap<>();
        response.put("status", "order_created");
        response.put("order_id", savedOrder.getId());
        response.put("sync_informes", syncStatus);

        return ResponseEntity.ok(response);
    }
}