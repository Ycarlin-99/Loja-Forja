# Diagrama Entidade-Relacionamento — Loja Forja

```mermaid
erDiagram
    CATEGORY ||--o{ PRODUCT : classifica
    BRAND ||--o{ PRODUCT : fabrica
    PRODUCT ||--o{ PRODUCT_IMAGE : possui
    PRODUCT ||--o{ CART_ITEM : referenciado_em
    PRODUCT ||--o{ ORDER_ITEM : referenciado_em

    USER ||--o| CUSTOMER : estende
    CUSTOMER ||--o{ ADDRESS : possui
    CUSTOMER ||--o{ ORDER : realiza

    USER ||--o| CART : possui
    CART ||--o{ CART_ITEM : contem

    ADDRESS ||--o{ ORDER : entrega_para
    ORDER ||--o{ ORDER_ITEM : contem
    ORDER ||--o| PAYMENT : possui

    CATEGORY {
        int id PK
        string name
        string slug
        text description
    }

    BRAND {
        int id PK
        string name
        string slug
    }

    PRODUCT {
        int id PK
        int category_id FK
        int brand_id FK
        string name
        string slug
        string product_type
        text description
        string flavor
        int weight_grams
        decimal price
        decimal promotional_price
        int stock_quantity
        boolean is_active
        datetime created_at
        datetime updated_at
    }

    PRODUCT_IMAGE {
        int id PK
        int product_id FK
        string image
        boolean is_primary
        int order
    }

    USER {
        int id PK
        string username
        string email
        string password
    }

    CUSTOMER {
        int id PK
        int user_id FK
        string phone
        string cpf
    }

    ADDRESS {
        int id PK
        int customer_id FK
        string recipient_name
        string zip_code
        string street
        string number
        string complement
        string neighborhood
        string city
        string state
        boolean is_default
    }

    CART {
        int id PK
        int user_id FK
        string session_key
        datetime created_at
        datetime updated_at
    }

    CART_ITEM {
        int id PK
        int cart_id FK
        int product_id FK
        int quantity
    }

    ORDER {
        int id PK
        int customer_id FK
        int address_id FK
        string status
        decimal total_amount
        datetime created_at
        datetime updated_at
    }

    ORDER_ITEM {
        int id PK
        int order_id FK
        int product_id FK
        int quantity
        decimal unit_price
    }

    PAYMENT {
        int id PK
        int order_id FK
        string provider
        string preference_id
        string external_payment_id
        string status
        decimal amount
        json raw_response
        datetime created_at
        datetime updated_at
    }
```

## Observações de modelagem

- `Product.current_price` é uma propriedade calculada (usa `promotional_price` quando definido, senão `price`) — não é uma coluna no banco.
- `Cart` pode existir sem pedido finalizado; ao criar um `Order`, os itens do carrinho são copiados para `OrderItem` (com `unit_price` "congelado" no momento da compra) e o carrinho é esvaziado.
- `Order.address` referencia o endereço no momento da compra. Como o relacionamento é uma FK (não uma cópia dos campos), alterar um `Address` depois retroage no pedido — ponto de atenção para uma eventual evolução (snapshot de endereço).
- `Payment` tem relação 1:1 com `Order`; o status do pedido (`Order.status`) é atualizado para `paid` via webhook do Mercado Pago quando o pagamento é aprovado.
