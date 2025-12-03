package main.java.com.provesi.pedidos.dto;

import lombok.Data;

@Data
public class OrderRequest {
    private Long product_id;
    private Integer cantidad;
}