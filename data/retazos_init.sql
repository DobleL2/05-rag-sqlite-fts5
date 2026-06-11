PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

DROP TABLE IF EXISTS faqs;
DROP TABLE IF EXISTS business_schedule;
DROP TABLE IF EXISTS business_settings;
DROP TABLE IF EXISTS inquiries;
DROP TABLE IF EXISTS availability_blocks;
DROP TABLE IF EXISTS rentals_detail;
DROP TABLE IF EXISTS transaction_items;
DROP TABLE IF EXISTS transactions;
DROP TABLE IF EXISTS customer_notes;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS inventory_log;
DROP TABLE IF EXISTS inventory;
DROP TABLE IF EXISTS pet_specifications;
DROP TABLE IF EXISTS product_tags;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS categories;

CREATE TABLE categories (
    id                TEXT PRIMARY KEY,
    slug              TEXT NOT NULL UNIQUE,
    name              TEXT NOT NULL,
    description       TEXT,
    image_url         TEXT,
    seo_title         TEXT,
    seo_description   TEXT,
    whatsapp_message  TEXT,
    featured          INTEGER NOT NULL DEFAULT 0 CHECK (featured IN (0, 1)),
    display_order     INTEGER DEFAULT 0,
    created_at        TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at        TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE products (
    id                TEXT PRIMARY KEY,
    slug              TEXT NOT NULL UNIQUE,
    name              TEXT NOT NULL,
    category_id       TEXT NOT NULL REFERENCES categories(id) ON DELETE RESTRICT ON UPDATE CASCADE,
    product_type      TEXT NOT NULL CHECK (product_type IN ('Alquiler', 'Venta', 'Ambos')),
    price_cents       INTEGER NOT NULL DEFAULT 0 CHECK (price_cents >= 0),
    deposit_cents     INTEGER NOT NULL DEFAULT 0 CHECK (deposit_cents >= 0),
    short_description TEXT,
    image_url         TEXT NOT NULL,
    status            TEXT NOT NULL DEFAULT 'Consultar disponibilidad' CHECK (status IN ('Disponible', 'Consultar disponibilidad', 'Agotado')),
    whatsapp_message  TEXT,
    size_label        TEXT,
    age_range_label   TEXT,
    active            INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at        TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at        TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE product_tags (
    product_id  TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    tag         TEXT NOT NULL,
    PRIMARY KEY (product_id, tag)
);

CREATE TABLE pet_specifications (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id         TEXT NOT NULL UNIQUE REFERENCES products(id) ON DELETE CASCADE,
    pet_size           TEXT NOT NULL CHECK (pet_size IN ('XS', 'S', 'M', 'L', 'XL', 'XXL')),
    lomo_min_cm        INTEGER,
    lomo_max_cm        INTEGER,
    pecho_min_cm       INTEGER,
    pecho_max_cm       INTEGER,
    cuello_min_cm      INTEGER,
    cuello_max_cm      INTEGER,
    breed_references   TEXT,
    garment_type       TEXT,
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

CREATE TABLE inventory (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id       TEXT NOT NULL UNIQUE REFERENCES products(id) ON DELETE CASCADE,
    total_units      INTEGER NOT NULL DEFAULT 0 CHECK (total_units >= 0),
    available_units  INTEGER NOT NULL DEFAULT 0 CHECK (available_units >= 0),
    condition        TEXT NOT NULL DEFAULT 'good' CHECK (condition IN ('excellent', 'good', 'fair', 'needs_repair')),
    last_inspected   TEXT,
    notes            TEXT,
    updated_at       TEXT NOT NULL DEFAULT (datetime('now')),
    CHECK (available_units <= total_units)
);

CREATE TABLE inventory_log (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id   TEXT NOT NULL REFERENCES products(id),
    delta        INTEGER NOT NULL,
    change_type  TEXT NOT NULL CHECK (change_type IN ('ingreso', 'venta', 'perdida', 'dano', 'devolucion', 'ajuste')),
    reference_id INTEGER,
    notes        TEXT,
    created_by   TEXT,
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE customers (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    whatsapp_number    TEXT NOT NULL UNIQUE,
    full_name          TEXT,
    email              TEXT,
    city               TEXT,
    preferred_contact  TEXT NOT NULL DEFAULT 'whatsapp' CHECK (preferred_contact IN ('whatsapp', 'phone', 'email')),
    total_transactions INTEGER NOT NULL DEFAULT 0 CHECK (total_transactions >= 0),
    total_spent_cents  INTEGER NOT NULL DEFAULT 0 CHECK (total_spent_cents >= 0),
    notes              TEXT,
    first_contact_at   TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at         TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE customer_notes (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id  INTEGER NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    note         TEXT NOT NULL,
    note_type    TEXT NOT NULL DEFAULT 'general' CHECK (note_type IN ('general', 'whatsapp', 'llamada', 'visita', 'incidente')),
    created_by   TEXT,
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE transactions (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id       INTEGER NOT NULL REFERENCES customers(id),
    transaction_type  TEXT NOT NULL CHECK (transaction_type IN ('rental', 'sale')),
    status            TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'confirmed', 'active', 'completed', 'cancelled')),
    total_cents       INTEGER NOT NULL DEFAULT 0 CHECK (total_cents >= 0),
    notes             TEXT,
    created_at        TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at        TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE transaction_items (
    id                     INTEGER PRIMARY KEY AUTOINCREMENT,
    transaction_id         INTEGER NOT NULL REFERENCES transactions(id) ON DELETE CASCADE,
    product_id             TEXT NOT NULL REFERENCES products(id),
    quantity               INTEGER NOT NULL DEFAULT 1 CHECK (quantity > 0),
    unit_price_cents       INTEGER NOT NULL CHECK (unit_price_cents >= 0),
    subtotal_cents         INTEGER NOT NULL CHECK (subtotal_cents >= 0),
    CHECK (subtotal_cents = quantity * unit_price_cents)
);

CREATE TABLE rentals_detail (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    transaction_id          INTEGER NOT NULL UNIQUE REFERENCES transactions(id) ON DELETE CASCADE,
    rental_date             TEXT NOT NULL,
    return_date             TEXT NOT NULL,
    actual_return_date      TEXT,
    deposit_cents           INTEGER NOT NULL DEFAULT 0 CHECK (deposit_cents >= 0),
    deposit_returned_cents  INTEGER NOT NULL DEFAULT 0 CHECK (deposit_returned_cents >= 0),
    return_condition        TEXT CHECK (return_condition IS NULL OR return_condition IN ('excellent', 'good', 'fair', 'damaged')),
    damage_notes            TEXT,
    returned                INTEGER NOT NULL DEFAULT 0 CHECK (returned IN (0, 1)),
    CHECK (deposit_returned_cents <= deposit_cents),
    CHECK (return_date >= rental_date)
);

CREATE TRIGGER trg_rentals_detail_requires_rental_insert
BEFORE INSERT ON rentals_detail
FOR EACH ROW
WHEN (SELECT transaction_type FROM transactions WHERE id = NEW.transaction_id) IS NULL
  OR (SELECT transaction_type FROM transactions WHERE id = NEW.transaction_id) != 'rental'
BEGIN
    SELECT RAISE(ABORT, 'rentals_detail requires a rental transaction');
END;

CREATE TRIGGER trg_rentals_detail_requires_rental_update
BEFORE UPDATE OF transaction_id ON rentals_detail
FOR EACH ROW
WHEN (SELECT transaction_type FROM transactions WHERE id = NEW.transaction_id) IS NULL
  OR (SELECT transaction_type FROM transactions WHERE id = NEW.transaction_id) != 'rental'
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

CREATE TABLE availability_blocks (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id    TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    block_date    TEXT NOT NULL,
    units_blocked INTEGER NOT NULL DEFAULT 1 CHECK (units_blocked > 0),
    reason        TEXT NOT NULL DEFAULT 'mantenimiento' CHECK (reason IN ('mantenimiento', 'limpieza', 'feriado', 'reserva_interna', 'otro')),
    notes         TEXT,
    created_at    TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (product_id, block_date)
);

CREATE TABLE inquiries (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id    INTEGER REFERENCES customers(id),
    product_id     TEXT REFERENCES products(id),
    inquiry_type   TEXT NOT NULL DEFAULT 'disponibilidad' CHECK (inquiry_type IN ('disponibilidad', 'talla', 'precio', 'mascotas', 'general')),
    status         TEXT NOT NULL DEFAULT 'pendiente' CHECK (status IN ('pendiente', 'respondido', 'convertido', 'descartado')),
    message        TEXT,
    transaction_id INTEGER REFERENCES transactions(id),
    notes          TEXT,
    created_at     TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at     TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE business_settings (
    id                      INTEGER PRIMARY KEY CHECK (id = 1),
    name                    TEXT NOT NULL DEFAULT 'Retazos',
    city                    TEXT NOT NULL DEFAULT 'Quito',
    address                 TEXT,
    whatsapp_number         TEXT,
    phone_number            TEXT,
    google_maps_embed_url   TEXT,
    instagram_url           TEXT,
    facebook_url            TEXT,
    tiktok_url              TEXT,
    site_url                TEXT NOT NULL DEFAULT 'https://retazos.com.ec',
    updated_at              TEXT NOT NULL DEFAULT (datetime('now'))
);

INSERT INTO business_settings (id) VALUES (1);

CREATE TABLE business_schedule (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    day_of_week   INTEGER NOT NULL CHECK (day_of_week BETWEEN 0 AND 6),
    open_time     TEXT,
    close_time    TEXT,
    closed        INTEGER NOT NULL DEFAULT 0 CHECK (closed IN (0, 1)),
    UNIQUE (day_of_week),
    CHECK (
        (closed = 1 AND open_time IS NULL AND close_time IS NULL)
        OR (closed = 0 AND open_time IS NOT NULL AND close_time IS NOT NULL AND close_time > open_time)
    )
);

CREATE TABLE faqs (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    question       TEXT NOT NULL,
    answer         TEXT NOT NULL,
    category       TEXT NOT NULL CHECK (category IN ('general', 'proceso', 'mascotas', 'precios')),
    display_order  INTEGER NOT NULL DEFAULT 0,
    active         INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at     TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at     TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_products_category   ON products(category_id);
CREATE INDEX idx_products_type       ON products(product_type);
CREATE INDEX idx_products_status     ON products(status);
CREATE INDEX idx_products_active     ON products(active);
CREATE INDEX idx_product_tags_tag    ON product_tags(tag);
CREATE INDEX idx_inventory_log_product   ON inventory_log(product_id);
CREATE INDEX idx_inventory_log_created   ON inventory_log(created_at);
CREATE INDEX idx_customers_whatsapp  ON customers(whatsapp_number);
CREATE INDEX idx_transactions_customer   ON transactions(customer_id);
CREATE INDEX idx_transactions_status     ON transactions(status);
CREATE INDEX idx_transactions_type       ON transactions(transaction_type);
CREATE INDEX idx_tx_items_transaction    ON transaction_items(transaction_id);
CREATE INDEX idx_tx_items_product        ON transaction_items(product_id);
CREATE INDEX idx_rentals_dates           ON rentals_detail(rental_date, return_date);
CREATE INDEX idx_rentals_returned        ON rentals_detail(returned);
CREATE INDEX idx_blocks_product_date     ON availability_blocks(product_id, block_date);
CREATE INDEX idx_inquiries_status        ON inquiries(status);
CREATE INDEX idx_inquiries_customer      ON inquiries(customer_id);
CREATE INDEX idx_inquiries_product       ON inquiries(product_id);
CREATE INDEX idx_inquiries_created       ON inquiries(created_at);
