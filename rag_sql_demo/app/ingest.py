from __future__ import annotations

import argparse
import sqlite3
from typing import Iterable

from .db import DEFAULT_DB_PATH, apply_rag_schema, connect
from .text import checksum, dumps_json, money, stable_int_id


def upsert_chunk(
    conn: sqlite3.Connection,
    *,
    source_table: str,
    source_pk: str,
    document_type: str,
    title: str,
    chunk_text: str,
    tags_text: str = "",
    metadata: dict,
    visibility_scope: str = "public",
) -> None:
    payload = dumps_json(metadata)
    row_id = stable_int_id(source_table, source_pk, document_type)
    digest = checksum("\n".join([title, chunk_text, tags_text, payload]))
    conn.execute(
        """
        INSERT INTO rag_chunks
            (id, source_table, source_pk, document_type, visibility_scope, title, chunk_text, tags_text, metadata_json, checksum)
        VALUES
            (?, ?, ?, ?, ?, ?, ?, ?, json(?), ?)
        ON CONFLICT(source_table, source_pk, document_type) DO UPDATE SET
            title = excluded.title,
            chunk_text = excluded.chunk_text,
            tags_text = excluded.tags_text,
            metadata_json = excluded.metadata_json,
            visibility_scope = excluded.visibility_scope,
            checksum = excluded.checksum,
            updated_at = CASE
                WHEN rag_chunks.checksum != excluded.checksum THEN datetime('now')
                ELSE rag_chunks.updated_at
            END
        """,
        (row_id, source_table, source_pk, document_type, visibility_scope, title, chunk_text, tags_text, payload, digest),
    )


def ingest_categories(conn: sqlite3.Connection) -> int:
    rows = conn.execute(
        """
        SELECT id, slug, name, description, seo_title, seo_description, whatsapp_message, featured
        FROM categories
        ORDER BY display_order, name
        """
    ).fetchall()
    for row in rows:
        text = "\n".join(
            part for part in [
                f"Categoria: {row['name']}",
                f"Slug: {row['slug']}",
                row["description"],
                f"SEO: {row['seo_title']} - {row['seo_description']}",
                f"Mensaje WhatsApp sugerido: {row['whatsapp_message']}",
            ] if part
        )
        upsert_chunk(
            conn,
            source_table="categories",
            source_pk=row["id"],
            document_type="category",
            title=row["name"],
            chunk_text=text,
            tags_text=f"categoria {row['slug']} {row['name']}",
            metadata={"category_id": row["id"], "slug": row["slug"], "featured": row["featured"]},
        )
    return len(rows)


def ingest_products(conn: sqlite3.Connection) -> int:
    rows = conn.execute(
        """
        SELECT
            p.id,
            p.slug,
            p.name,
            p.category_id,
            c.name AS category_name,
            p.product_type,
            p.price_cents,
            p.deposit_cents,
            p.short_description,
            p.status,
            p.size_label,
            p.age_range_label,
            p.active,
            GROUP_CONCAT(DISTINCT pt.tag) AS tags_text,
            ps.pet_size,
            ps.lomo_min_cm,
            ps.lomo_max_cm,
            ps.pecho_min_cm,
            ps.pecho_max_cm,
            ps.cuello_min_cm,
            ps.cuello_max_cm,
            ps.breed_references,
            ps.garment_type
        FROM products p
        JOIN categories c ON c.id = p.category_id
        LEFT JOIN product_tags pt ON pt.product_id = p.id
        LEFT JOIN pet_specifications ps ON ps.product_id = p.id
        WHERE p.active = 1
        GROUP BY p.id
        ORDER BY c.display_order, p.name
        """
    ).fetchall()
    for row in rows:
        tags = row["tags_text"] or ""
        pet_lines = []
        if row["pet_size"]:
            pet_lines = [
                f"Talla mascota: {row['pet_size']}",
                f"Lomo: {row['lomo_min_cm']}-{row['lomo_max_cm']} cm",
                f"Pecho: {row['pecho_min_cm']}-{row['pecho_max_cm']} cm",
                f"Cuello: {row['cuello_min_cm']}-{row['cuello_max_cm']} cm",
                f"Razas de referencia: {row['breed_references']}",
                f"Tipo de prenda: {row['garment_type']}",
            ]
        text = "\n".join(
            part for part in [
                f"Producto: {row['name']}",
                f"Categoria: {row['category_name']}",
                f"Tipo: {row['product_type']}",
                f"Precio: {money(row['price_cents'])}",
                f"Deposito: {money(row['deposit_cents'])}",
                f"Estado: {row['status']}",
                f"Talla: {row['size_label']}",
                f"Rango de edad: {row['age_range_label']}",
                row["short_description"],
                f"Tags: {tags}",
                *pet_lines,
            ] if part
        )
        upsert_chunk(
            conn,
            source_table="products",
            source_pk=row["id"],
            document_type="product",
            title=row["name"],
            chunk_text=text,
            tags_text=tags,
            metadata={
                "category_id": row["category_id"],
                "category_name": row["category_name"],
                "product_type": row["product_type"],
                "status": row["status"],
                "size_label": row["size_label"],
                "pet_size": row["pet_size"],
                "tags_text": tags,
            },
        )
    return len(rows)


def ingest_faqs(conn: sqlite3.Connection) -> int:
    rows = conn.execute(
        """
        SELECT id, question, answer, category, display_order
        FROM faqs
        WHERE active = 1
        ORDER BY display_order, id
        """
    ).fetchall()
    for row in rows:
        text = f"Pregunta frecuente: {row['question']}\nRespuesta: {row['answer']}\nCategoria FAQ: {row['category']}"
        upsert_chunk(
            conn,
            source_table="faqs",
            source_pk=str(row["id"]),
            document_type="faq",
            title=row["question"],
            chunk_text=text,
            tags_text=f"faq {row['category']} preguntas frecuentes",
            metadata={"faq_category": row["category"], "display_order": row["display_order"]},
        )
    return len(rows)


def ingest_business(conn: sqlite3.Connection) -> int:
    settings = conn.execute("SELECT * FROM business_settings WHERE id = 1").fetchone()
    if settings:
        text = "\n".join(
            part for part in [
                f"Negocio: {settings['name']}",
                f"Ciudad: {settings['city']}",
                f"Direccion: {settings['address']}",
                f"WhatsApp: {settings['whatsapp_number']}",
                f"Telefono: {settings['phone_number']}",
                f"Instagram: {settings['instagram_url']}",
                f"Facebook: {settings['facebook_url']}",
                f"TikTok: {settings['tiktok_url']}",
                f"Sitio web: {settings['site_url']}",
            ] if part
        )
        upsert_chunk(
            conn,
            source_table="business_settings",
            source_pk="1",
            document_type="business_settings",
            title="Datos del negocio Retazos",
            chunk_text=text,
            tags_text="negocio direccion whatsapp telefono redes ubicacion retazos",
            metadata={"city": settings["city"], "business_id": 1},
        )
    schedule_rows = conn.execute("SELECT day_of_week, open_time, close_time, closed FROM business_schedule ORDER BY day_of_week").fetchall()
    days = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"]
    lines = []
    for row in schedule_rows:
        day = days[row["day_of_week"]]
        if row["closed"]:
            lines.append(f"{day}: cerrado")
        else:
            lines.append(f"{day}: {row['open_time']} a {row['close_time']}")
    if lines:
        upsert_chunk(
            conn,
            source_table="business_schedule",
            source_pk="weekly",
            document_type="business_schedule",
            title="Horario de atencion Retazos",
            chunk_text="Horario de atencion:\n" + "\n".join(lines),
            tags_text="horario atencion lunes martes miercoles jueves viernes sabado domingo cerrado",
            metadata={"business_id": 1, "days": days},
        )
    return (1 if settings else 0) + (1 if lines else 0)


def ingest_all(conn: sqlite3.Connection, reset: bool = True) -> dict[str, int]:
    if reset:
        apply_rag_schema(conn)
    counts = {
        "categories": ingest_categories(conn),
        "products": ingest_products(conn),
        "faqs": ingest_faqs(conn),
        "business": ingest_business(conn),
    }
    conn.commit()
    return counts


def main(argv: Iterable[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Build public RAG chunks and FTS5 index for Retazos.")
    parser.add_argument("--db", default=str(DEFAULT_DB_PATH), help="Path to SQLite database")
    parser.add_argument("--no-reset", action="store_true", help="Do not recreate rag_* tables")
    args = parser.parse_args(argv)
    conn = connect(args.db)
    counts = ingest_all(conn, reset=not args.no_reset)
    total = conn.execute("SELECT COUNT(*) FROM rag_chunks").fetchone()[0]
    conn.close()
    print("RAG ingest completed")
    for name, count in counts.items():
        print(f"{name}: {count}")
    print(f"rag_chunks: {total}")


if __name__ == "__main__":
    main()
