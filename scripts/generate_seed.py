#!/usr/bin/env python3
from __future__ import annotations

import argparse
import random
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "retazos.sqlite"
SCHEMA_PATH = DATA_DIR / "retazos_init.sql"
SEED_SQL_PATH = DATA_DIR / "seed_retazos.sql"
TODAY = date(2026, 6, 10)
RNG = random.Random(20260610)


CATEGORIES = [
    ("disfraces-ninos", "disfraces-para-ninos", "Disfraces para ninos", "Heroes, princesas, animales y personajes para fiestas infantiles.", 1),
    ("disfraces-ninas", "disfraces-para-ninas", "Disfraces para ninas", "Vestidos, hadas, princesas y personajes favoritos.", 1),
    ("disfraces-adultos", "disfraces-para-adultos", "Disfraces para adultos", "Opciones para eventos, fiestas tematicas y comparsas.", 1),
    ("accesorios", "accesorios", "Accesorios", "Capas, pelucas, sombreros, mascaras y complementos.", 0),
    ("navidad", "disfraces-navidad", "Navidad", "Trajes navidenos para eventos escolares y familiares.", 1),
    ("halloween", "disfraces-halloween", "Halloween", "Brujas, vampiros, esqueletos, calabazas y terror suave.", 1),
    ("mascotas-disfraces", "disfraces-para-perros", "Disfraces para perros", "Disfraces comodos para perros pequenos y medianos.", 1),
    ("mascotas-ropa", "ropa-para-perros", "Ropa para perros", "Abrigos, chompas, camisetas y prendas para mascotas.", 0),
    ("tematicos", "disfraces-tematicos", "Tematicos", "Oficios, epocas, fantasia, cine y cultura pop.", 0),
    ("liquidacion", "liquidacion", "Liquidacion", "Productos de venta con descuento y stock limitado.", 0),
]

PRODUCT_THEMES = {
    "disfraces-ninos": ["Spiderman", "Batman", "Superman", "Dinosaurio", "Pirata", "Astronauta", "Leon", "Policia", "Bombero", "Mago", "Mario", "Ninja"],
    "disfraces-ninas": ["Elsa", "Anna", "Unicornio", "Hada", "Princesa rosa", "Moana", "Mirabel", "Sirena", "Caperucita", "Mariposa", "Gatubela", "Bailarina"],
    "disfraces-adultos": ["Pirata adulto", "Charleston", "Vampiro elegante", "Reina medieval", "Payaso clasico", "Rockero", "Cleopatra", "Doctor", "Chef", "Detective"],
    "accesorios": ["Capa negra", "Corona dorada", "Sombrero pirata", "Varita magica", "Mascara veneciana", "Peluca azul", "Antifaz", "Orejas de gato", "Espada foam", "Alas de hada"],
    "navidad": ["Papa Noel", "Mama Noel", "Reno", "Duende", "Arbol navideno", "Estrella", "Pastorcito", "Angel", "Muneco de nieve", "Rey mago"],
    "halloween": ["Bruja", "Vampiro", "Esqueleto", "Calabaza", "Fantasma", "Zombie", "Murcielago", "Momia", "Diablito", "Catrina"],
    "mascotas-disfraces": ["Superperro", "Abeja", "Dinosaurio perro", "Leon mascota", "Batman perro", "Reno mascota", "Pirata perro", "Calabaza perro", "Chef mascota", "Tiburon perro"],
    "mascotas-ropa": ["Chompa polar", "Impermeable", "Camiseta rayas", "Abrigo acolchado", "Hoodie mascota", "Pijama perro", "Chaleco reflectivo", "Saco tejido", "Bandana", "Camiseta Ecuador"],
    "tematicos": ["Egipcio", "Medieval", "Hippie", "Vaquero", "Disco 80s", "Marinero", "Aviador", "Robot", "Arlequin", "Griego"],
    "liquidacion": ["Set mascara", "Tutú colorido", "Sombrero fiesta", "Guantes largos", "Antifaz glitter", "Capa infantil", "Collar hawaiano", "Nariz payaso", "Diadema unicornio", "Panuelo pirata"],
}

TAG_BY_CATEGORY = {
    "disfraces-ninos": ["ninos", "superheroes", "fiesta-infantil", "colegio", "alquiler"],
    "disfraces-ninas": ["ninas", "princesas", "fantasia", "fiesta-infantil", "alquiler"],
    "disfraces-adultos": ["adultos", "evento", "tematico", "alquiler"],
    "accesorios": ["accesorios", "complementos", "venta", "alquiler"],
    "navidad": ["navidad", "diciembre", "colegio", "alquiler"],
    "halloween": ["halloween", "octubre", "terror", "alquiler"],
    "mascotas-disfraces": ["mascotas", "perros", "disfraz", "alquiler"],
    "mascotas-ropa": ["mascotas", "perros", "ropa", "venta"],
    "tematicos": ["tematicos", "evento", "adultos", "alquiler"],
    "liquidacion": ["liquidacion", "oferta", "venta"],
}

FIRST_NAMES = ["Ana", "Maria", "Sofia", "Camila", "Valentina", "Daniela", "Paula", "Carolina", "Andrea", "Gabriela", "Luis", "Carlos", "Diego", "Andres", "Jorge", "Mateo", "Sebastian", "Nicolas", "Daniel", "Juan"]
LAST_NAMES = ["Perez", "Garcia", "Rodriguez", "Lopez", "Vera", "Mendoza", "Cevallos", "Paredes", "Salazar", "Castro", "Torres", "Morales", "Vargas", "Benitez", "Ortega", "Sanchez"]
CITIES = ["Quito", "Cumbaya", "Tumbaco", "Sangolqui", "Valle de los Chillos", "Calderon", "Conocoto", "Pomasqui"]


def slugify(value: str) -> str:
    return value.lower().replace(" ", "-").replace("/", "-").replace("--", "-")


def dt(days: int) -> str:
    return datetime.combine(TODAY + timedelta(days=days), datetime.min.time()).strftime("%Y-%m-%d %H:%M:%S")


def d(days: int) -> str:
    return (TODAY + timedelta(days=days)).isoformat()


def phone(existing: set[str]) -> str:
    while True:
        number = "5939" + "".join(str(RNG.randint(0, 9)) for _ in range(8))
        if number not in existing:
            existing.add(number)
            return number


def execute_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA_PATH.read_text())


def insert_categories(conn: sqlite3.Connection) -> None:
    for order, (cid, slug, name, desc, featured) in enumerate(CATEGORIES, start=1):
        conn.execute(
            """
            INSERT INTO categories
            (id, slug, name, description, image_url, seo_title, seo_description, whatsapp_message, featured, display_order)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (cid, slug, name, desc, f"/images/categories/{slug}.jpg", f"{name} en Quito", desc, f"Hola, quiero informacion sobre {name}.", featured, order),
        )


def build_products(conn: sqlite3.Connection, target: int = 200) -> list[dict]:
    products: list[dict] = []
    sizes = ["2-4 anos", "4-6 anos", "6-8 anos", "8-10 anos", "10-12 anos", "XS", "S", "M", "L", "XL", "Talla unica"]
    pet_sizes = ["XS", "S", "M", "L", "XL", "XXL"]
    statuses = ["Disponible", "Disponible", "Disponible", "Consultar disponibilidad", "Agotado"]
    per_category = target // len(CATEGORIES)
    extras = target % len(CATEGORIES)
    index = 0
    for c_index, (cid, *_rest) in enumerate(CATEGORIES):
        count = per_category + (1 if c_index < extras else 0)
        themes = PRODUCT_THEMES[cid]
        for i in range(count):
            theme = themes[i % len(themes)]
            variant = ["clasico", "premium", "colorido", "deluxe", "basico"][i // len(themes) % 5]
            name = f"{theme} {variant}".title()
            pid = f"{slugify(theme)}-{variant}-{index:03d}"
            is_pet = cid.startswith("mascotas")
            is_sale_category = cid in {"mascotas-ropa", "liquidacion"}
            product_type = "Venta" if is_sale_category else RNG.choices(["Alquiler", "Ambos", "Venta"], weights=[65, 25, 10])[0]
            if cid == "accesorios":
                product_type = RNG.choices(["Alquiler", "Ambos", "Venta"], weights=[25, 30, 45])[0]
            base_price = RNG.randint(600, 2800) if product_type != "Venta" else RNG.randint(500, 3500)
            if cid in {"disfraces-adultos", "tematicos"}:
                base_price += RNG.randint(700, 1800)
            if cid.startswith("mascotas"):
                base_price = RNG.randint(700, 2200)
            deposit = 0 if product_type == "Venta" else RNG.choice([500, 800, 1000, 1200, 1500, 2000])
            size = RNG.choice(pet_sizes if is_pet else sizes)
            age = None if is_pet or cid in {"disfraces-adultos", "accesorios", "tematicos", "liquidacion"} else RNG.choice(["2-4 anos", "4-6 anos", "6-8 anos", "8-10 anos", "10-12 anos"])
            status = RNG.choice(statuses)
            product = {
                "id": pid,
                "slug": pid,
                "name": name,
                "category_id": cid,
                "product_type": product_type,
                "price_cents": base_price,
                "deposit_cents": deposit,
                "size_label": size,
                "age_range_label": age,
                "status": status,
                "is_pet": is_pet,
            }
            products.append(product)
            conn.execute(
                """
                INSERT INTO products
                (id, slug, name, category_id, product_type, price_cents, deposit_cents, short_description, image_url, status, whatsapp_message, size_label, age_range_label, active)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    pid,
                    pid,
                    name,
                    cid,
                    product_type,
                    base_price,
                    deposit,
                    f"{name} disponible para eventos en Quito.",
                    f"/images/products/{pid}.jpg",
                    status,
                    f"Hola, quiero consultar disponibilidad de {name}.",
                    size,
                    age,
                    0 if status == "Agotado" and RNG.random() < 0.15 else 1,
                ),
            )
            tags = set(TAG_BY_CATEGORY[cid])
            tags.update(RNG.sample(["popular", "nuevo", "foto-real", "comodo", "economico", "premium", "quito"], k=RNG.randint(1, 3)))
            for tag in sorted(tags):
                conn.execute("INSERT INTO product_tags (product_id, tag) VALUES (?, ?)", (pid, tag))
            if is_pet:
                pet_size = size
                base = {"XS": 20, "S": 25, "M": 32, "L": 40, "XL": 48, "XXL": 56}[pet_size]
                conn.execute(
                    """
                    INSERT INTO pet_specifications
                    (product_id, pet_size, lomo_min_cm, lomo_max_cm, pecho_min_cm, pecho_max_cm, cuello_min_cm, cuello_max_cm, breed_references, garment_type)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (pid, pet_size, base, base + 5, base + 8, base + 16, max(15, base - 6), base + 1, RNG.choice(["Poodle, Schnauzer", "French poodle, mestizo pequeno", "Beagle, Cocker", "Bulldog frances, Pug"]), RNG.choice(["Disfraz completo", "Chompa", "Camiseta", "Abrigo"])),
                )
            index += 1
    return products


def insert_inventory(conn: sqlite3.Connection, products: list[dict]) -> None:
    for product in products:
        total = RNG.randint(1, 8)
        if product["status"] == "Agotado":
            available = 0
        else:
            available = RNG.randint(1, total)
        condition = RNG.choices(["excellent", "good", "fair", "needs_repair"], weights=[25, 55, 15, 5])[0]
        conn.execute(
            "INSERT INTO inventory (product_id, total_units, available_units, condition, last_inspected, notes) VALUES (?, ?, ?, ?, ?, ?)",
            (product["id"], total, available, condition, d(-RNG.randint(1, 90)), "Stock inicial verificado"),
        )
        conn.execute(
            "INSERT INTO inventory_log (product_id, delta, change_type, notes, created_by, created_at) VALUES (?, ?, 'ingreso', ?, 'seed', ?)",
            (product["id"], total, "Carga inicial de inventario", dt(-RNG.randint(120, 360))),
        )


def insert_customers(conn: sqlite3.Connection, count: int = 250) -> list[int]:
    phones: set[str] = set()
    ids: list[int] = []
    for i in range(count):
        first = RNG.choice(FIRST_NAMES)
        last = f"{RNG.choice(LAST_NAMES)} {RNG.choice(LAST_NAMES)}"
        full = f"{first} {last}"
        email = f"{slugify(first)}.{slugify(last.split()[0])}{i}@example.com" if RNG.random() < 0.62 else None
        conn.execute(
            """
            INSERT INTO customers (whatsapp_number, full_name, email, city, preferred_contact, notes, first_contact_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (phone(phones), full, email, RNG.choice(CITIES), RNG.choices(["whatsapp", "phone", "email"], weights=[88, 7, 5])[0], RNG.choice([None, "Prefiere retirar en la tarde", "Cliente frecuente", "Consulta por tallas antes de reservar"]), dt(-RNG.randint(1, 420))),
        )
        ids.append(conn.execute("SELECT last_insert_rowid()").fetchone()[0])
    return ids


def insert_business(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        UPDATE business_settings
        SET address = ?, whatsapp_number = ?, phone_number = ?, google_maps_embed_url = ?, instagram_url = ?, facebook_url = ?, tiktok_url = ?
        WHERE id = 1
        """,
        ("Av. Republica y Eloy Alfaro, Quito", "593987898342", "022555123", "https://maps.google.com/?q=Retazos+Quito", "https://instagram.com/retazosquito", "https://facebook.com/retazosquito", "https://tiktok.com/@retazosquito"),
    )
    schedule = [
        (0, "10:00", "18:30", 0),
        (1, "10:00", "18:30", 0),
        (2, "10:00", "18:30", 0),
        (3, "10:00", "18:30", 0),
        (4, "10:00", "19:00", 0),
        (5, "10:00", "16:00", 0),
        (6, None, None, 1),
    ]
    conn.executemany("INSERT INTO business_schedule (day_of_week, open_time, close_time, closed) VALUES (?, ?, ?, ?)", schedule)
    faqs = [
        ("Como reservo un disfraz?", "Escribenos por WhatsApp, confirmamos talla y fecha, y se separa con abono.", "proceso"),
        ("Cuanto dura el alquiler?", "El alquiler regular cubre retiro y devolucion en la fecha acordada.", "proceso"),
        ("Puedo probarme antes?", "Si, coordinamos una visita en horario de atencion.", "general"),
        ("Tienen disfraces para perros?", "Si, manejamos tallas XS a XXL segun medidas de lomo, pecho y cuello.", "mascotas"),
        ("Se devuelve el deposito?", "Si el producto vuelve completo y en buen estado, se devuelve el deposito.", "precios"),
        ("Hacen entregas a domicilio?", "Podemos coordinar envio dentro de Quito con costo adicional.", "general"),
    ]
    for i in range(36):
        q, a, cat = faqs[i % len(faqs)]
        suffix = "" if i < len(faqs) else f" ({i // len(faqs) + 1})"
        conn.execute("INSERT INTO faqs (question, answer, category, display_order, active) VALUES (?, ?, ?, ?, 1)", (q + suffix, a, cat, i + 1))


def insert_transactions(conn: sqlite3.Connection, products: list[dict], customers: list[int], count: int = 800) -> list[dict]:
    product_by_type = {
        "rental": [p for p in products if p["product_type"] in {"Alquiler", "Ambos"}],
        "sale": [p for p in products if p["product_type"] in {"Venta", "Ambos"}],
    }
    txs: list[dict] = []
    for _ in range(count):
        tx_type = RNG.choices(["rental", "sale"], weights=[72, 28])[0]
        start_offset = RNG.randint(-240, 75)
        if tx_type == "rental":
            rental_date = TODAY + timedelta(days=start_offset)
            return_date = rental_date + timedelta(days=RNG.randint(2, 5))
            if return_date < TODAY:
                status = RNG.choices(["completed", "active", "cancelled"], weights=[82, 12, 6])[0]
            elif rental_date <= TODAY <= return_date:
                status = RNG.choices(["active", "confirmed", "cancelled"], weights=[78, 17, 5])[0]
            else:
                status = RNG.choices(["confirmed", "pending", "cancelled"], weights=[68, 24, 8])[0]
            created_at = datetime.combine(rental_date - timedelta(days=RNG.randint(2, 30)), datetime.min.time()).strftime("%Y-%m-%d %H:%M:%S")
        else:
            rental_date = None
            return_date = None
            status = RNG.choices(["completed", "confirmed", "pending", "cancelled"], weights=[74, 12, 8, 6])[0]
            created_at = dt(start_offset)
        customer_id = RNG.choice(customers)
        cur = conn.execute(
            "INSERT INTO transactions (customer_id, transaction_type, status, total_cents, notes, created_at, updated_at) VALUES (?, ?, ?, 0, ?, ?, ?)",
            (customer_id, tx_type, status, RNG.choice([None, "Cliente solicita confirmacion por WhatsApp", "Retiro en local", "Pago parcial registrado"]), created_at, created_at),
        )
        tx_id = cur.lastrowid
        items = RNG.randint(1, 3)
        chosen = RNG.sample(product_by_type[tx_type], k=items)
        total = 0
        deposit_total = 0
        for product in chosen:
            qty = 1 if tx_type == "rental" else RNG.choices([1, 2, 3], weights=[82, 14, 4])[0]
            unit = product["price_cents"]
            subtotal = qty * unit
            total += subtotal
            deposit_total += qty * product["deposit_cents"]
            conn.execute(
                "INSERT INTO transaction_items (transaction_id, product_id, quantity, unit_price_cents, subtotal_cents) VALUES (?, ?, ?, ?, ?)",
                (tx_id, product["id"], qty, unit, subtotal),
            )
        conn.execute("UPDATE transactions SET total_cents = ? WHERE id = ?", (total, tx_id))
        if tx_type == "rental":
            returned = 1 if status == "completed" else 0
            condition = None
            actual_return = None
            damage_notes = None
            returned_deposit = 0
            if returned:
                condition = RNG.choices(["excellent", "good", "fair", "damaged"], weights=[34, 49, 13, 4])[0]
                actual_return = (return_date + timedelta(days=RNG.choice([-1, 0, 0, 0, 1, 2]))).isoformat()
                returned_deposit = deposit_total if condition in {"excellent", "good"} else max(0, deposit_total - RNG.choice([200, 500, 800, 1000]))
                damage_notes = None if condition in {"excellent", "good"} else "Requiere limpieza o reparacion menor"
            conn.execute(
                """
                INSERT INTO rentals_detail
                (transaction_id, rental_date, return_date, actual_return_date, deposit_cents, deposit_returned_cents, return_condition, damage_notes, returned)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (tx_id, rental_date.isoformat(), return_date.isoformat(), actual_return, deposit_total, returned_deposit, condition, damage_notes, returned),
            )
        txs.append({"id": tx_id, "customer_id": customer_id, "type": tx_type, "status": status, "products": [p["id"] for p in chosen], "created_at": created_at})
    return txs


def insert_notes(conn: sqlite3.Connection, customers: list[int]) -> None:
    note_texts = ["Consulta por talla disponible", "Se envio catalogo por WhatsApp", "Cliente confirma retiro en local", "Pidio opciones economicas", "Solicita fotos reales", "Prefiere pago por transferencia", "Se recordo fecha de devolucion"]
    for _ in range(620):
        conn.execute(
            "INSERT INTO customer_notes (customer_id, note, note_type, created_by, created_at) VALUES (?, ?, ?, ?, ?)",
            (RNG.choice(customers), RNG.choice(note_texts), RNG.choices(["general", "whatsapp", "llamada", "visita", "incidente"], weights=[35, 45, 8, 9, 3])[0], RNG.choice(["admin", "ventas", "seed"]), dt(-RNG.randint(0, 330))),
        )


def insert_inquiries(conn: sqlite3.Connection, products: list[dict], customers: list[int], txs: list[dict], count: int = 1000) -> None:
    converted_txs = RNG.sample(txs, k=min(220, len(txs)))
    for tx in converted_txs:
        product_id = RNG.choice(tx["products"])
        conn.execute(
            """
            INSERT INTO inquiries (customer_id, product_id, inquiry_type, status, message, transaction_id, notes, created_at, updated_at)
            VALUES (?, ?, ?, 'convertido', ?, ?, ?, ?, ?)
            """,
            (tx["customer_id"], product_id, RNG.choice(["disponibilidad", "talla", "precio"]), "Hola, sigue disponible para la fecha que necesito?", tx["id"], "Lead convertido a transaccion", tx["created_at"], tx["created_at"]),
        )
    for _ in range(count - len(converted_txs)):
        product = RNG.choice(products) if RNG.random() < 0.86 else None
        inquiry_type = "general" if product is None else RNG.choices(["disponibilidad", "talla", "precio", "mascotas", "general"], weights=[46, 18, 17, 10, 9])[0]
        conn.execute(
            """
            INSERT INTO inquiries (customer_id, product_id, inquiry_type, status, message, notes, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (RNG.choice(customers) if RNG.random() < 0.92 else None, product["id"] if product else None, inquiry_type, RNG.choices(["pendiente", "respondido", "descartado"], weights=[22, 64, 14])[0], RNG.choice(["Hola, tienen disponibilidad?", "Me ayudan con la talla?", "Cual es el precio final?", "Necesito para evento escolar", "Tienen fotos reales?"]), RNG.choice([None, "Responder con opciones similares", "Cliente compara precios", "Enviar medidas"]), dt(-RNG.randint(0, 180)), dt(-RNG.randint(0, 170))),
        )


def insert_blocks(conn: sqlite3.Connection, products: list[dict]) -> None:
    used: set[tuple[str, str]] = set()
    for _ in range(170):
        product = RNG.choice(products)
        block_day = d(RNG.randint(-15, 120))
        key = (product["id"], block_day)
        if key in used:
            continue
        used.add(key)
        total_units = conn.execute("SELECT total_units FROM inventory WHERE product_id = ?", (product["id"],)).fetchone()[0]
        conn.execute(
            "INSERT INTO availability_blocks (product_id, block_date, units_blocked, reason, notes, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (product["id"], block_day, RNG.randint(1, max(1, min(2, total_units))), RNG.choice(["mantenimiento", "limpieza", "feriado", "reserva_interna", "otro"]), RNG.choice(["Lavado programado", "Separado para vitrina", "Revision de costuras", "Bloqueo preventivo"]), dt(-RNG.randint(0, 30))),
        )


def insert_inventory_logs(conn: sqlite3.Connection, txs: list[dict]) -> None:
    for tx in txs:
        if tx["status"] == "cancelled":
            continue
        for product_id in tx["products"]:
            if tx["type"] == "sale":
                conn.execute("INSERT INTO inventory_log (product_id, delta, change_type, reference_id, notes, created_by, created_at) VALUES (?, -1, 'venta', ?, 'Salida por venta', 'seed', ?)", (product_id, tx["id"], tx["created_at"]))
            elif tx["status"] == "completed":
                conn.execute("INSERT INTO inventory_log (product_id, delta, change_type, reference_id, notes, created_by, created_at) VALUES (?, 1, 'devolucion', ?, 'Devolucion de alquiler', 'seed', ?)", (product_id, tx["id"], tx["created_at"]))
    product_ids = [row[0] for row in conn.execute("SELECT id FROM products")]
    current = conn.execute("SELECT COUNT(*) FROM inventory_log").fetchone()[0]
    for _ in range(max(0, 900 - current)):
        conn.execute(
            "INSERT INTO inventory_log (product_id, delta, change_type, notes, created_by, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (RNG.choice(product_ids), RNG.choice([-1, 1, 1, 2]), RNG.choice(["ajuste", "ingreso", "perdida", "dano"]), RNG.choice(["Ajuste por conteo", "Reposicion", "Baja por desgaste", "Reparacion registrada"]), RNG.choice(["admin", "inventario", "seed"]), dt(-RNG.randint(0, 360))),
        )


def refresh_customer_metrics(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        UPDATE customers
        SET total_transactions = (
                SELECT COUNT(*) FROM transactions t
                WHERE t.customer_id = customers.id AND t.status != 'cancelled'
            ),
            total_spent_cents = (
                SELECT COALESCE(SUM(total_cents), 0) FROM transactions t
                WHERE t.customer_id = customers.id AND t.status != 'cancelled'
            )
        """
    )


VALIDATIONS = {
    "foreign_key_check": "PRAGMA foreign_key_check",
    "inventory_available_lte_total": "SELECT * FROM inventory WHERE available_units > total_units",
    "subtotal_matches_quantity": "SELECT * FROM transaction_items WHERE subtotal_cents != quantity * unit_price_cents",
    "transaction_total_matches_items": """
        SELECT t.id FROM transactions t
        JOIN transaction_items ti ON ti.transaction_id = t.id
        GROUP BY t.id
        HAVING t.total_cents != SUM(ti.subtotal_cents)
    """,
    "rentals_have_detail": """
        SELECT t.id FROM transactions t
        LEFT JOIN rentals_detail rd ON rd.transaction_id = t.id
        WHERE t.transaction_type = 'rental' AND rd.id IS NULL
    """,
    "sales_do_not_have_detail": """
        SELECT t.id FROM transactions t
        JOIN rentals_detail rd ON rd.transaction_id = t.id
        WHERE t.transaction_type = 'sale'
    """,
    "converted_inquiries_have_transaction": "SELECT * FROM inquiries WHERE status = 'convertido' AND transaction_id IS NULL",
    "nonconverted_inquiries_without_transaction": "SELECT * FROM inquiries WHERE status != 'convertido' AND transaction_id IS NOT NULL",
    "pet_specs_only_pet_categories": """
        SELECT ps.id FROM pet_specifications ps
        JOIN products p ON p.id = ps.product_id
        WHERE p.category_id NOT IN ('mascotas-disfraces', 'mascotas-ropa')
    """,
}


def validate(conn: sqlite3.Connection) -> None:
    failures = []
    for name, query in VALIDATIONS.items():
        rows = conn.execute(query).fetchall()
        if rows:
            failures.append((name, len(rows)))
    if failures:
        detail = ", ".join(f"{name}: {count}" for name, count in failures)
        raise RuntimeError(f"Validation failed: {detail}")


def export_seed_sql(conn: sqlite3.Connection) -> None:
    lines = ["PRAGMA foreign_keys = ON;", "BEGIN TRANSACTION;"]
    settings = conn.execute(
        """
        SELECT name, city, address, whatsapp_number, phone_number, google_maps_embed_url,
               instagram_url, facebook_url, tiktok_url, site_url, updated_at
        FROM business_settings
        WHERE id = 1
        """
    ).fetchone()
    quoted_settings = [conn.execute("SELECT quote(?)", (value,)).fetchone()[0] for value in settings]
    lines.append(
        "UPDATE business_settings SET "
        f"name = {quoted_settings[0]}, "
        f"city = {quoted_settings[1]}, "
        f"address = {quoted_settings[2]}, "
        f"whatsapp_number = {quoted_settings[3]}, "
        f"phone_number = {quoted_settings[4]}, "
        f"google_maps_embed_url = {quoted_settings[5]}, "
        f"instagram_url = {quoted_settings[6]}, "
        f"facebook_url = {quoted_settings[7]}, "
        f"tiktok_url = {quoted_settings[8]}, "
        f"site_url = {quoted_settings[9]}, "
        f"updated_at = {quoted_settings[10]} "
        "WHERE id = 1;"
    )
    ordered_tables = [
        "categories",
        "products",
        "product_tags",
        "pet_specifications",
        "inventory",
        "customers",
        "customer_notes",
        "transactions",
        "transaction_items",
        "rentals_detail",
        "inventory_log",
        "availability_blocks",
        "inquiries",
        "business_schedule",
        "faqs",
    ]
    for table in ordered_tables:
        for row in conn.execute(f"SELECT * FROM {table}"):
            values = ",".join(conn.execute("SELECT quote(?)", (value,)).fetchone()[0] for value in row)
            lines.append(f'INSERT INTO "{table}" VALUES({values});')
    lines.append("COMMIT;")
    SEED_SQL_PATH.write_text("\n".join(lines) + "\n")


def counts(conn: sqlite3.Connection) -> dict[str, int]:
    tables = [
        "categories", "products", "product_tags", "pet_specifications", "inventory", "inventory_log",
        "customers", "customer_notes", "transactions", "transaction_items", "rentals_detail",
        "availability_blocks", "inquiries", "business_settings", "business_schedule", "faqs",
    ]
    return {table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in tables}


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Retazos SQLite demo database and seed SQL.")
    parser.add_argument("--db", type=Path, default=DB_PATH)
    args = parser.parse_args()
    DATA_DIR.mkdir(exist_ok=True)
    if args.db.exists():
        args.db.unlink()
    conn = sqlite3.connect(args.db)
    conn.execute("PRAGMA foreign_keys = ON")
    execute_schema(conn)
    insert_categories(conn)
    products = build_products(conn, 200)
    insert_inventory(conn, products)
    customers = insert_customers(conn, 250)
    insert_business(conn)
    txs = insert_transactions(conn, products, customers, 800)
    insert_notes(conn, customers)
    insert_inquiries(conn, products, customers, txs, 1000)
    insert_blocks(conn, products)
    insert_inventory_logs(conn, txs)
    refresh_customer_metrics(conn)
    validate(conn)
    export_seed_sql(conn)
    conn.commit()
    summary = counts(conn)
    conn.close()
    print(f"Generated {args.db}")
    print(f"Generated {SEED_SQL_PATH}")
    for table, count in summary.items():
        print(f"{table}: {count}")


if __name__ == "__main__":
    main()
