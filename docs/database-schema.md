# Retazos — Database Schema

Base de datos SQLite para el sistema de inventario y gestión de **Retazos** (alquiler y venta de disfraces + ropa para perros, Quito).

> **Estado:** Especificación de diseño. No implementado aún.  
> **Tecnología:** SQLite 3.x  
> **Actualizado:** 2026-06-10

---

## 1. Resumen del modelo

El modelo cubre siete módulos:

| Módulo | Tablas | Propósito |
|--------|--------|-----------|
| **Catálogo** | `categories`, `products`, `product_tags`, `pet_specifications` | Datos del sitio web y tienda |
| **Inventario** | `inventory`, `inventory_log` | Stock físico y auditoría |
| **Clientes** | `customers`, `customer_notes` | Perfiles y comunicación |
| **Transacciones** | `transactions`, `transaction_items`, `rentals_detail` | Alquileres y ventas |
| **Disponibilidad** | `availability_blocks` | Bloqueos manuales de fechas |
| **Leads** | `inquiries` | Consultas entrantes por WhatsApp |
| **Configuración** | `business_settings`, `business_schedule`, `faqs` | Datos operativos del negocio |

**Convenciones:**
- Precios almacenados en **centavos** como `INTEGER` (ej. `800` = $8.00) para evitar errores de punto flotante.
- Sin tipo `ENUM` nativo en SQLite → se usa `TEXT` + `CHECK (col IN (...))`.
- Sin tipo `BOOLEAN` → `INTEGER` con `CHECK (col IN (0, 1))`.
- `created_at` y `updated_at` como `TEXT` en formato ISO 8601 (`YYYY-MM-DD HH:MM:SS`).
- FKs requieren `PRAGMA foreign_keys = ON` al iniciar la conexión.
- `inventory.available_units` representa unidades físicas operativas antes de reservas; la disponibilidad neta se calcula restando alquileres activos y bloqueos manuales.

---

## 2. Diagrama ERD

```mermaid
erDiagram
    categories ||--o{ products : "tiene"
    products ||--o{ product_tags : "tiene"
    products |o--o| pet_specifications : "tiene"
    products ||--o| inventory : "tiene"
    inventory ||--o{ inventory_log : "registra"
    customers ||--o{ customer_notes : "tiene"
    customers ||--o{ transactions : "realiza"
    customers ||--o{ inquiries : "genera"
    transactions ||--o{ transaction_items : "contiene"
    transactions |o--o| rentals_detail : "detalla"
    transactions |o--o{ inquiries : "convierte"
    transaction_items }o--|| products : "referencia"
    products ||--o{ availability_blocks : "bloquea"
    products ||--o{ inquiries : "recibe"

    categories {
        TEXT id PK
        TEXT slug UK
        TEXT name
        TEXT description
        TEXT image_url
        TEXT seo_title
        TEXT seo_description
        TEXT whatsapp_message
        INTEGER featured
    }

    products {
        TEXT id PK
        TEXT slug UK
        TEXT name
        TEXT category_id FK
        TEXT product_type
        INTEGER price_cents
        INTEGER deposit_cents
        TEXT short_description
        TEXT image_url
        TEXT status
        TEXT whatsapp_message
        TEXT size_label
        TEXT age_range_label
    }

    inventory {
        INTEGER id PK
        TEXT product_id FK
        INTEGER total_units
        INTEGER available_units
        TEXT condition
    }

    customers {
        INTEGER id PK
        TEXT whatsapp_number UK
        TEXT full_name
        TEXT email
        TEXT city
    }

    transactions {
        INTEGER id PK
        INTEGER customer_id FK
        TEXT transaction_type
        TEXT status
        INTEGER total_cents
    }

    rentals_detail {
        INTEGER id PK
        INTEGER transaction_id FK
        TEXT rental_date
        TEXT return_date
        INTEGER deposit_cents
        TEXT return_condition
    }

    product_tags {
        TEXT product_id PK FK
        TEXT tag PK
    }

    pet_specifications {
        INTEGER id PK
        TEXT product_id FK
        TEXT pet_size
        INTEGER lomo_min_cm
        INTEGER lomo_max_cm
        INTEGER pecho_min_cm
        INTEGER pecho_max_cm
        INTEGER cuello_min_cm
        INTEGER cuello_max_cm
    }

    inventory_log {
        INTEGER id PK
        TEXT product_id FK
        INTEGER delta
        TEXT change_type
        INTEGER reference_id
    }

    customer_notes {
        INTEGER id PK
        INTEGER customer_id FK
        TEXT note
        TEXT note_type
    }

    transaction_items {
        INTEGER id PK
        INTEGER transaction_id FK
        TEXT product_id FK
        INTEGER quantity
        INTEGER unit_price_cents
        INTEGER subtotal_cents
    }

    availability_blocks {
        INTEGER id PK
        TEXT product_id FK
        TEXT block_date
        INTEGER units_blocked
        TEXT reason
    }

    inquiries {
        INTEGER id PK
        INTEGER customer_id FK
        TEXT product_id FK
        TEXT inquiry_type
        TEXT status
        INTEGER transaction_id FK
    }

    business_settings {
        INTEGER id PK
        TEXT name
        TEXT city
        TEXT whatsapp_number
        TEXT site_url
    }

    business_schedule {
        INTEGER id PK
        INTEGER day_of_week UK
        TEXT open_time
        TEXT close_time
        INTEGER closed
    }

    faqs {
        INTEGER id PK
        TEXT question
        TEXT answer
        TEXT category
        INTEGER active
    }
```

Nota: `business_settings` es una fila única; `business_schedule` depende de ella de forma conceptual, no mediante FK.

---

## 3. DDL por módulo

### 3.1 Módulo Catálogo

```sql
-- ============================================================
-- CATEGORIES
-- ============================================================
CREATE TABLE categories (
    id                TEXT PRIMARY KEY,             -- slug como PK, ej. "disfraces-ninos"
    slug              TEXT NOT NULL UNIQUE,          -- URL-friendly, ej. "disfraces-para-ninos"
    name              TEXT NOT NULL,                 -- Nombre visible, ej. "Disfraces para niños"
    description       TEXT,
    image_url         TEXT,
    seo_title         TEXT,
    seo_description   TEXT,
    whatsapp_message  TEXT,
    featured          INTEGER NOT NULL DEFAULT 0
        CHECK (featured IN (0, 1)),
    display_order     INTEGER DEFAULT 0,
    created_at        TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at        TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ============================================================
-- PRODUCTS
-- ============================================================
CREATE TABLE products (
    id                TEXT PRIMARY KEY,              -- ej. "spiderman-nino-6-8"
    slug              TEXT NOT NULL UNIQUE,
    name              TEXT NOT NULL,
    category_id       TEXT NOT NULL
        REFERENCES categories(id) ON DELETE RESTRICT ON UPDATE CASCADE,
    product_type      TEXT NOT NULL
        CHECK (product_type IN ('Alquiler', 'Venta', 'Ambos')),
    price_cents       INTEGER NOT NULL DEFAULT 0
        CHECK (price_cents >= 0),
    deposit_cents     INTEGER NOT NULL DEFAULT 0
        CHECK (deposit_cents >= 0),
    short_description TEXT,
    image_url         TEXT NOT NULL,
    status            TEXT NOT NULL DEFAULT 'Consultar disponibilidad'
        CHECK (status IN ('Disponible', 'Consultar disponibilidad', 'Agotado')),
    whatsapp_message  TEXT,
    -- Tallas para ropa humana (texto libre por simplicidad)
    size_label        TEXT,                          -- ej. "Talla única (S–L)", "6–8 años"
    age_range_label   TEXT,                          -- ej. "6–8 años"
    -- Flags
    active            INTEGER NOT NULL DEFAULT 1
        CHECK (active IN (0, 1)),
    created_at        TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at        TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ============================================================
-- PRODUCT_TAGS (M:N productos ↔ etiquetas)
-- ============================================================
CREATE TABLE product_tags (
    product_id  TEXT NOT NULL
        REFERENCES products(id) ON DELETE CASCADE,
    tag         TEXT NOT NULL,                       -- slug libre, ej. "superheroes", "ninos"
    PRIMARY KEY (product_id, tag)
);

-- ============================================================
-- PET_SPECIFICATIONS (1:1 con products, solo mascotas)
-- ============================================================
CREATE TABLE pet_specifications (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id         TEXT NOT NULL UNIQUE
        REFERENCES products(id) ON DELETE CASCADE,
    pet_size           TEXT NOT NULL
        CHECK (pet_size IN ('XS', 'S', 'M', 'L', 'XL', 'XXL')),
    -- Lomo: base del cuello → base de la cola
    lomo_min_cm        INTEGER,
    lomo_max_cm        INTEGER,
    -- Pecho: alrededor de la parte más ancha
    pecho_min_cm       INTEGER,
    pecho_max_cm       INTEGER,
    -- Cuello: alrededor de la base del cuello
    cuello_min_cm      INTEGER,
    cuello_max_cm      INTEGER,
    breed_references   TEXT,                         -- ej. "Schnauzer, Poodle mediano"
    garment_type       TEXT,                         -- ej. "Disfraz completo", "Suéter"
    CHECK (lomo_min_cm IS NULL OR lomo_min_cm >= 0),
    CHECK (lomo_max_cm IS NULL OR lomo_max_cm >= 0),
    CHECK (pecho_min_cm IS NULL OR pecho_min_cm >= 0),
    CHECK (pecho_max_cm IS NULL OR pecho_max_cm >= 0),
    CHECK (cuello_min_cm IS NULL OR cuello_min_cm >= 0),
    CHECK (cuello_max_cm IS NULL OR cuello_max_cm >= 0),
    CHECK (lomo_min_cm IS NULL OR lomo_max_cm IS NULL OR lomo_min_cm <= lomo_max_cm),
    CHECK (pecho_min_cm IS NULL OR pecho_max_cm IS NULL OR pecho_min_cm <= pecho_max_cm),
    CHECK (cuello_min_cm IS NULL OR cuello_max_cm IS NULL OR cuello_min_cm <= cuello_max_cm)
);
```

---

### 3.2 Módulo Inventario

```sql
-- ============================================================
-- INVENTORY (stock actual por producto)
-- ============================================================
CREATE TABLE inventory (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id       TEXT NOT NULL UNIQUE
        REFERENCES products(id) ON DELETE CASCADE,
    total_units      INTEGER NOT NULL DEFAULT 0
        CHECK (total_units >= 0),
    available_units  INTEGER NOT NULL DEFAULT 0
        CHECK (available_units >= 0),
    -- Condición general del stock de este producto
    condition        TEXT NOT NULL DEFAULT 'good'
        CHECK (condition IN ('excellent', 'good', 'fair', 'needs_repair')),
    last_inspected   TEXT,
    notes            TEXT,
    updated_at       TEXT NOT NULL DEFAULT (datetime('now')),
    CHECK (available_units <= total_units)
);

-- ============================================================
-- INVENTORY_LOG (auditoría de cambios de stock)
-- ============================================================
CREATE TABLE inventory_log (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id   TEXT NOT NULL
        REFERENCES products(id),
    delta        INTEGER NOT NULL,                   -- positivo = ingreso, negativo = baja
    change_type  TEXT NOT NULL
        CHECK (change_type IN ('ingreso', 'venta', 'perdida', 'dano', 'devolucion', 'ajuste')),
    reference_id INTEGER,                            -- transaction_id si aplica
    notes        TEXT,
    created_by   TEXT,                               -- usuario del sistema (para cuando haya auth)
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);
```

---

### 3.3 Módulo Clientes

```sql
-- ============================================================
-- CUSTOMERS
-- ============================================================
CREATE TABLE customers (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    -- WhatsApp es el identificador principal del negocio
    whatsapp_number    TEXT NOT NULL UNIQUE,         -- sin espacios ni +, ej. "593987898342"
    full_name          TEXT,
    email              TEXT,
    city               TEXT,
    preferred_contact  TEXT NOT NULL DEFAULT 'whatsapp'
        CHECK (preferred_contact IN ('whatsapp', 'phone', 'email')),
    -- Métricas básicas (actualizadas en triggers o lógica de negocio)
    total_transactions INTEGER NOT NULL DEFAULT 0
        CHECK (total_transactions >= 0),
    total_spent_cents  INTEGER NOT NULL DEFAULT 0
        CHECK (total_spent_cents >= 0),
    notes              TEXT,
    first_contact_at   TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at         TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ============================================================
-- CUSTOMER_NOTES (historial de comunicación)
-- ============================================================
CREATE TABLE customer_notes (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id  INTEGER NOT NULL
        REFERENCES customers(id) ON DELETE CASCADE,
    note         TEXT NOT NULL,
    note_type    TEXT NOT NULL DEFAULT 'general'
        CHECK (note_type IN ('general', 'whatsapp', 'llamada', 'visita', 'incidente')),
    created_by   TEXT,
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);
```

---

### 3.4 Módulo Transacciones

```sql
-- ============================================================
-- TRANSACTIONS (encabezado: alquiler o venta)
-- ============================================================
CREATE TABLE transactions (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id       INTEGER NOT NULL
        REFERENCES customers(id),
    transaction_type  TEXT NOT NULL
        CHECK (transaction_type IN ('rental', 'sale')),
    status            TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'confirmed', 'active', 'completed', 'cancelled')),
    -- Debe coincidir con SUM(transaction_items.subtotal_cents); mantener en lógica de aplicación o triggers.
    total_cents       INTEGER NOT NULL DEFAULT 0
        CHECK (total_cents >= 0),
    notes             TEXT,
    created_at        TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at        TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ============================================================
-- TRANSACTION_ITEMS (líneas de la transacción)
-- Permite alquilar/vender varios productos en una sola transacción
-- ============================================================
CREATE TABLE transaction_items (
    id                     INTEGER PRIMARY KEY AUTOINCREMENT,
    transaction_id         INTEGER NOT NULL
        REFERENCES transactions(id) ON DELETE CASCADE,
    product_id             TEXT NOT NULL
        REFERENCES products(id),
    quantity               INTEGER NOT NULL DEFAULT 1
        CHECK (quantity > 0),
    unit_price_cents       INTEGER NOT NULL
        CHECK (unit_price_cents >= 0),
    subtotal_cents         INTEGER NOT NULL               -- quantity × unit_price_cents
        CHECK (subtotal_cents >= 0),
    CHECK (subtotal_cents = quantity * unit_price_cents)
);

-- ============================================================
-- RENTALS_DETAIL (datos exclusivos de alquileres)
-- 1:1 con transactions donde transaction_type = 'rental'
-- ============================================================
CREATE TABLE rentals_detail (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    transaction_id       INTEGER NOT NULL UNIQUE
        REFERENCES transactions(id) ON DELETE CASCADE,
    rental_date          TEXT NOT NULL,                   -- fecha de retiro (ISO 8601)
    return_date          TEXT NOT NULL,                   -- fecha acordada de devolución
    actual_return_date   TEXT,                            -- fecha real de devolución
    deposit_cents        INTEGER NOT NULL DEFAULT 0
        CHECK (deposit_cents >= 0),
    deposit_returned_cents INTEGER NOT NULL DEFAULT 0
        CHECK (deposit_returned_cents >= 0),
    return_condition     TEXT
        CHECK (return_condition IS NULL OR return_condition IN ('excellent', 'good', 'fair', 'damaged')),
    damage_notes         TEXT,
    -- Estado de devolución
    returned             INTEGER NOT NULL DEFAULT 0
        CHECK (returned IN (0, 1)),
    CHECK (deposit_returned_cents <= deposit_cents),
    CHECK (return_date >= rental_date)
);

CREATE TRIGGER trg_rentals_detail_requires_rental_insert
BEFORE INSERT ON rentals_detail
FOR EACH ROW
WHEN (
    SELECT transaction_type
    FROM transactions
    WHERE id = NEW.transaction_id
) IS NULL
 OR (
    SELECT transaction_type
    FROM transactions
    WHERE id = NEW.transaction_id
) != 'rental'
BEGIN
    SELECT RAISE(ABORT, 'rentals_detail requires a rental transaction');
END;

CREATE TRIGGER trg_rentals_detail_requires_rental_update
BEFORE UPDATE OF transaction_id ON rentals_detail
FOR EACH ROW
WHEN (
    SELECT transaction_type
    FROM transactions
    WHERE id = NEW.transaction_id
) IS NULL
 OR (
    SELECT transaction_type
    FROM transactions
    WHERE id = NEW.transaction_id
) != 'rental'
BEGIN
    SELECT RAISE(ABORT, 'rentals_detail requires a rental transaction');
END;

CREATE TRIGGER trg_transactions_keep_rental_detail_valid
BEFORE UPDATE OF transaction_type ON transactions
FOR EACH ROW
WHEN NEW.transaction_type != 'rental'
 AND EXISTS (SELECT 1 FROM rentals_detail WHERE transaction_id = OLD.id)
BEGIN
    SELECT RAISE(ABORT, 'cannot change transaction_type while rentals_detail exists');
END;
```

---

### 3.5 Módulo Disponibilidad

```sql
-- ============================================================
-- AVAILABILITY_BLOCKS (bloqueos manuales por producto y fecha)
--
-- La disponibilidad real de un producto en una fecha dada se calcula:
--   disponible = inventory.available_units
--              - SUM(cantidades en alquileres activos que cubren esa fecha)
--              - SUM(units_blocked ese día)
-- ============================================================
CREATE TABLE availability_blocks (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id    TEXT NOT NULL
        REFERENCES products(id) ON DELETE CASCADE,
    block_date    TEXT NOT NULL,                          -- ISO 8601 date "YYYY-MM-DD"
    units_blocked INTEGER NOT NULL DEFAULT 1
        CHECK (units_blocked > 0),
    reason        TEXT NOT NULL DEFAULT 'mantenimiento'
        CHECK (reason IN ('mantenimiento', 'limpieza', 'feriado', 'reserva_interna', 'otro')),
    notes         TEXT,
    created_at    TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (product_id, block_date)
);
```

---

### 3.6 Módulo Leads / Consultas

```sql
-- ============================================================
-- INQUIRIES (consultas entrantes — principalmente por WhatsApp)
-- ============================================================
CREATE TABLE inquiries (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id    INTEGER                                -- NULL si el cliente no está registrado aún
        REFERENCES customers(id),
    product_id     TEXT                                   -- NULL si la consulta es general
        REFERENCES products(id),
    inquiry_type   TEXT NOT NULL DEFAULT 'disponibilidad'
        CHECK (inquiry_type IN ('disponibilidad', 'talla', 'precio', 'mascotas', 'general')),
    status         TEXT NOT NULL DEFAULT 'pendiente'
        CHECK (status IN ('pendiente', 'respondido', 'convertido', 'descartado')),
    -- Texto libre del mensaje original (opcional)
    message        TEXT,
    -- Si se convirtió en transacción
    transaction_id INTEGER
        REFERENCES transactions(id),
    notes          TEXT,
    created_at     TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at     TEXT NOT NULL DEFAULT (datetime('now'))
);
```

---

### 3.7 Módulo Configuración

```sql
-- ============================================================
-- BUSINESS_SETTINGS (fila única — id siempre = 1)
-- ============================================================
CREATE TABLE business_settings (
    id                      INTEGER PRIMARY KEY CHECK (id = 1),
    name                    TEXT NOT NULL DEFAULT 'Retazos',
    city                    TEXT NOT NULL DEFAULT 'Quito',
    address                 TEXT,
    whatsapp_number         TEXT,                         -- ej. "593987898342"
    phone_number            TEXT,
    google_maps_embed_url   TEXT,
    instagram_url           TEXT,
    facebook_url            TEXT,
    tiktok_url              TEXT,
    site_url                TEXT NOT NULL DEFAULT 'https://retazos.com.ec',
    updated_at              TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Insertar la fila única al crear la DB
INSERT INTO business_settings (id) VALUES (1);

-- ============================================================
-- BUSINESS_SCHEDULE (horarios de atención)
-- ============================================================
CREATE TABLE business_schedule (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    day_of_week   INTEGER NOT NULL                        -- 0=Lunes … 6=Domingo
        CHECK (day_of_week BETWEEN 0 AND 6),
    open_time     TEXT,                                   -- "HH:MM", NULL si cerrado
    close_time    TEXT,                                   -- "HH:MM", NULL si cerrado
    closed        INTEGER NOT NULL DEFAULT 0
        CHECK (closed IN (0, 1)),
    UNIQUE (day_of_week),
    CHECK (
        (closed = 1 AND open_time IS NULL AND close_time IS NULL)
        OR (closed = 0 AND open_time IS NOT NULL AND close_time IS NOT NULL AND close_time > open_time)
    )
);

-- ============================================================
-- FAQS
-- ============================================================
CREATE TABLE faqs (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    question       TEXT NOT NULL,
    answer         TEXT NOT NULL,
    category       TEXT NOT NULL
        CHECK (category IN ('general', 'proceso', 'mascotas', 'precios')),
    display_order  INTEGER NOT NULL DEFAULT 0,
    active         INTEGER NOT NULL DEFAULT 1
        CHECK (active IN (0, 1)),
    created_at     TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at     TEXT NOT NULL DEFAULT (datetime('now'))
);
```

---

## 4. Índices y PRAGMA de arranque

```sql
-- Activar foreign keys (debe ejecutarse en cada conexión)
PRAGMA foreign_keys = ON;

-- Activar WAL para mejor concurrencia en escritura
PRAGMA journal_mode = WAL;

-- ── Catálogo ──────────────────────────────────────────────
CREATE INDEX idx_products_category   ON products(category_id);
CREATE INDEX idx_products_type       ON products(product_type);
CREATE INDEX idx_products_status     ON products(status);
CREATE INDEX idx_products_active     ON products(active);
CREATE INDEX idx_product_tags_tag    ON product_tags(tag);

-- ── Inventario ────────────────────────────────────────────
CREATE INDEX idx_inventory_log_product   ON inventory_log(product_id);
CREATE INDEX idx_inventory_log_created   ON inventory_log(created_at);

-- ── Clientes ──────────────────────────────────────────────
CREATE INDEX idx_customers_whatsapp  ON customers(whatsapp_number);

-- ── Transacciones ─────────────────────────────────────────
CREATE INDEX idx_transactions_customer   ON transactions(customer_id);
CREATE INDEX idx_transactions_status     ON transactions(status);
CREATE INDEX idx_transactions_type       ON transactions(transaction_type);
CREATE INDEX idx_tx_items_transaction    ON transaction_items(transaction_id);
CREATE INDEX idx_tx_items_product        ON transaction_items(product_id);
CREATE INDEX idx_rentals_dates           ON rentals_detail(rental_date, return_date);
CREATE INDEX idx_rentals_returned        ON rentals_detail(returned);

-- ── Disponibilidad ────────────────────────────────────────
CREATE INDEX idx_blocks_product_date     ON availability_blocks(product_id, block_date);

-- ── Leads ─────────────────────────────────────────────────
CREATE INDEX idx_inquiries_status        ON inquiries(status);
CREATE INDEX idx_inquiries_customer      ON inquiries(customer_id);
CREATE INDEX idx_inquiries_product       ON inquiries(product_id);
CREATE INDEX idx_inquiries_created       ON inquiries(created_at);
```

---

## 5. Queries de ejemplo

### 5.1 Disponibilidad de un producto para una fecha

```sql
-- ¿Cuántas unidades disponibles hay del producto 'spiderman-nino-6-8' el 2026-07-15?
WITH
  active_rentals AS (
    SELECT COALESCE(SUM(ti.quantity), 0) AS rented_units
    FROM   transaction_items ti
    JOIN   transactions t       ON t.id = ti.transaction_id
    JOIN   rentals_detail rd    ON rd.transaction_id = t.id
    WHERE  ti.product_id = 'spiderman-nino-6-8'
      AND  t.status IN ('confirmed', 'active')
      AND  rd.rental_date  <= '2026-07-15'
      AND  rd.return_date  >= '2026-07-15'
      AND  rd.returned = 0
  ),
  blocks AS (
    SELECT COALESCE(SUM(units_blocked), 0) AS blocked
    FROM   availability_blocks
    WHERE  product_id = 'spiderman-nino-6-8'
      AND  block_date = '2026-07-15'
  )
SELECT
  i.total_units,
  i.available_units,
  (SELECT rented_units FROM active_rentals) AS en_alquiler,
  (SELECT blocked FROM blocks)         AS bloqueadas,
  i.available_units
    - (SELECT rented_units FROM active_rentals)
    - (SELECT blocked FROM blocks)       AS disponibles_neto
FROM inventory i
WHERE i.product_id = 'spiderman-nino-6-8';
```

---

### 5.2 Historial de alquileres de un cliente

```sql
-- Todos los alquileres del cliente con WhatsApp 593987898342
SELECT
    t.id              AS transaccion_id,
    t.status,
    t.total_cents / 100.0   AS total_usd,
    rd.rental_date,
    rd.return_date,
    rd.actual_return_date,
    rd.deposit_cents / 100.0 AS deposito_usd,
    rd.return_condition,
    GROUP_CONCAT(p.name, ', ') AS productos
FROM transactions t
JOIN customers c             ON c.id = t.customer_id
JOIN rentals_detail rd       ON rd.transaction_id = t.id
JOIN transaction_items ti    ON ti.transaction_id = t.id
JOIN products p              ON p.id = ti.product_id
WHERE c.whatsapp_number = '593987898342'
  AND t.transaction_type = 'rental'
GROUP BY t.id
ORDER BY rd.rental_date DESC;
```

---

### 5.3 Productos más consultados (leads) y más alquilados

```sql
-- Top 10 productos por consultas + alquileres combinados
SELECT
    p.name,
    p.product_type,
    COUNT(DISTINCT i.id)  AS total_consultas,
    COUNT(DISTINCT CASE WHEN t.id IS NOT NULL THEN ti.id END) AS total_alquileres
FROM products p
LEFT JOIN inquiries i         ON i.product_id = p.id
LEFT JOIN transaction_items ti ON ti.product_id = p.id
LEFT JOIN transactions t       ON t.id = ti.transaction_id
                               AND t.transaction_type = 'rental'
                               AND t.status != 'cancelled'
GROUP BY p.id
ORDER BY (
    COUNT(DISTINCT i.id)
    + COUNT(DISTINCT CASE WHEN t.id IS NOT NULL THEN ti.id END)
) DESC
LIMIT 10;
```

---

### 5.4 Stock bajo (productos con menos de 2 unidades disponibles)

```sql
SELECT
    p.name,
    p.product_type,
    i.total_units,
    i.available_units,
    i.condition
FROM inventory i
JOIN products p ON p.id = i.product_id
WHERE i.available_units < 2
  AND p.active = 1
ORDER BY i.available_units ASC, p.name;
```

---

### 5.5 Alquileres pendientes de devolución (vencidos)

```sql
SELECT
    t.id                AS transaccion_id,
    c.full_name,
    c.whatsapp_number,
    rd.return_date,
    julianday('now') - julianday(rd.return_date) AS dias_de_retraso,
    GROUP_CONCAT(p.name, ', ') AS productos,
    rd.deposit_cents / 100.0   AS deposito_usd
FROM transactions t
JOIN customers c           ON c.id = t.customer_id
JOIN rentals_detail rd     ON rd.transaction_id = t.id
JOIN transaction_items ti  ON ti.transaction_id = t.id
JOIN products p            ON p.id = ti.product_id
WHERE t.transaction_type = 'rental'
  AND t.status = 'active'
  AND rd.returned = 0
  AND rd.return_date < date('now')
GROUP BY t.id
ORDER BY dias_de_retraso DESC;
```

---

## 6. Guía de migración desde JSON estático

Cuando exista contenido estático en `/content/`, puede importarse a SQLite con un script de seed.

### Mapeo `categories.json` → tabla `categories`

| Campo JSON | Campo DB | Notas |
|---|---|---|
| `id` | `id` | Igual |
| `slug` | `slug` | Igual |
| `name` | `name` | Igual |
| `description` | `description` | Igual |
| `image` | `image_url` | Igual |
| `seoTitle` | `seo_title` | camelCase → snake_case |
| `seoDescription` | `seo_description` | camelCase → snake_case |
| `whatsappMessage` | `whatsapp_message` | camelCase → snake_case |
| `featured` | `featured` | `true`/`false` → `1`/`0` |

### Mapeo `catalog.json` → tablas `products`, `product_tags`, `pet_specifications`

| Campo JSON | Campo DB | Notas |
|---|---|---|
| `id` | `products.id` | Igual |
| `slug` | `products.slug` | Igual |
| `name` | `products.name` | Igual |
| `category` | `products.category_id` | Igual |
| `type` | `products.product_type` | Igual (Alquiler/Venta/Ambos) |
| `price` | `products.price_cents` | Quitar `$`, multiplicar × 100 |
| `deposit` | `products.deposit_cents` | Quitar `$`, multiplicar × 100 |
| `shortDescription` | `products.short_description` | camelCase → snake_case |
| `image` | `products.image_url` | Igual |
| `status` | `products.status` | Igual |
| `whatsappMessage` | `products.whatsapp_message` | camelCase → snake_case |
| `size` | `products.size_label` | Texto libre |
| `ageRange` | `products.age_range_label` | Texto libre |
| `tags[]` | `product_tags` (una fila por tag) | |
| `petSize` | `pet_specifications.pet_size` | Solo si existe |
| Medidas de mascota | `pet_specifications.*_min/max_cm` | Parsear rangos "20-24" → 20, 24 |

### Inicializar inventario para productos existentes

```sql
-- Después del seed de products, crear una fila de inventario por producto
-- con stock 1 como punto de partida (ajustar manualmente)
INSERT INTO inventory (product_id, total_units, available_units)
SELECT id, 1, 1
FROM   products
WHERE  id NOT IN (SELECT product_id FROM inventory);
```

---

## Apéndice — Script de inicialización completo

```sql
-- retazos_init.sql
-- Ejecutar una sola vez para crear el schema completo

PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

-- [pegar aquí todos los CREATE TABLE del documento en orden]
-- 1. categories
-- 2. products
-- 3. product_tags
-- 4. pet_specifications
-- 5. inventory
-- 6. inventory_log
-- 7. customers
-- 8. customer_notes
-- 9. transactions
-- 10. transaction_items
-- 11. rentals_detail
-- 12. availability_blocks
-- 13. inquiries
-- 14. business_settings
-- 15. business_schedule
-- 16. faqs
-- 17. triggers de integridad
-- [pegar aquí todos los CREATE INDEX]
```
