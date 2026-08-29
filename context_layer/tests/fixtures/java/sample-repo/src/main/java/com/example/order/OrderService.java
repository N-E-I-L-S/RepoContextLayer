package com.example.order;

import org.springframework.stereotype.Service;

@Service
public class OrderService {

    private final OrderRepository repository;
    private String id;

    public OrderService(OrderRepository repository) {
        this.repository = repository;
    }

    public Order createOrder(OrderRequest request) {
        validate(request);
        return repository.save(request);
    }

    private void validate(OrderRequest request) {
        if (request == null) {
            throw new IllegalArgumentException();
        }
    }
}