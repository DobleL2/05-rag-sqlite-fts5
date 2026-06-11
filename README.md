# Retazos RAG SQL Workshop

Este proyecto incluye una base SQLite generada con datos sinteticos realistas y scripts reproducibles.

Es un workshop pedagógico para implementar RAG minimalista sobre SQL usando **SQLite + FTS5**, con **Ollama opcional** para generación local y una UI en **Streamlit**.

## Quickstart

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m rag_sql_demo.app.ingest
.venv/bin/streamlit run rag_sql_demo/streamlit_app.py
```

Abre la URL que muestre Streamlit, normalmente `http://localhost:8501`.

## Archivos

- `data/retazos.sqlite`: base SQLite ya generada.
- `data/retazos_init.sql`: schema ejecutable, indices y triggers.
- `data/seed_retazos.sql`: datos sinteticos en orden de dependencias.
- `scripts/generate_seed.py`: generador reproducible de la DB y el seed.
- `docs/database-schema.md`: documentacion del modelo.
- `docs/rag-sql.md`: analisis de enfoques RAG SQL.
- `rag_sql_demo/`: implementacion pedagogica de SQLite + FTS5 para RAG.
- `notebooks/`: notebooks de enseñanza paso a paso.

## Estructura

```text
05-rag-sql/
  README.md
  requirements.txt
  Makefile
  LICENSE
  data/
    retazos.sqlite
    retazos_init.sql
    seed_retazos.sql
  docs/
    database-schema.md
    rag-sql.md
  scripts/
    generate_seed.py
  rag_sql_demo/
    streamlit_app.py
    app/
    eval/
    sql/
  notebooks/
```

## Regenerar Todo

```bash
python3 scripts/generate_seed.py
```

Con Makefile:

```bash
make seed
make ingest
make eval
make streamlit
```

## Reconstruir Desde SQL

```bash
sqlite3 retazos_rebuild.sqlite < data/retazos_init.sql
sqlite3 retazos_rebuild.sqlite < data/seed_retazos.sql
```

## Validaciones Rapidas

```sql
PRAGMA foreign_keys = ON;
PRAGMA foreign_key_check;

SELECT * FROM inventory WHERE available_units > total_units;

SELECT *
FROM transaction_items
WHERE subtotal_cents != quantity * unit_price_cents;

SELECT t.id, t.total_cents, SUM(ti.subtotal_cents) AS calculated_total
FROM transactions t
JOIN transaction_items ti ON ti.transaction_id = t.id
GROUP BY t.id
HAVING t.total_cents != calculated_total;
```

## RAG SQL Demo

### Arquitectura General

```mermaid
flowchart TB
    subgraph Data["Base de datos Retazos"]
        A["retazos.sqlite<br/>Tablas operacionales"]
        A1["Contenido público<br/>products, categories, faqs, horarios"]
        A2["Contenido sensible<br/>customers, transactions, logs"]
        A --> A1
        A --> A2
    end

    subgraph RAG["Capa RAG SQLite"]
        B["ingest.py<br/>Construye documentos públicos"]
        C["rag_chunks<br/>Documentos lógicos + metadata"]
        D["rag_chunks_fts<br/>Índice FTS5"]
        B --> C
        C --> D
    end

    subgraph Query["Pregunta y recuperación"]
        E["Pregunta del usuario"]
        F["fts_query()<br/>Limpieza de términos"]
        G["MATCH + bm25()<br/>Top-k chunks"]
        H["Contexto recuperado<br/>texto + source ids"]
        E --> F
        F --> G
        D --> G
        G --> H
    end

    subgraph Answer["Respuesta"]
        I["build_prompt()<br/>instrucciones + contexto"]
        J{"¿Ollama disponible?"}
        K["Ollama<br/>gemma2 u otro modelo"]
        L["Fallback extractivo"]
        M["Respuesta final<br/>con fuentes"]
        H --> I
        I --> J
        J -->|sí| K
        J -->|no / falla| L
        K --> M
        L --> M
    end

    subgraph Interfaces["Interfaces"]
        N["CLI"]
        O["Streamlit<br/>Chat RAG"]
        P["Admin / Evals<br/>Reindexar + Recall@K"]
        Q["Notebooks pedagógicos"]
    end

    A1 --> B
    A2 -. "excluido del RAG público" .-> B
    N --> E
    O --> E
    Q --> E
    P --> B
    P --> G
```

La idea central es que `retazos.sqlite` sigue siendo la fuente de verdad. La capa RAG deriva documentos públicos en `rag_chunks`, los indexa con FTS5 y recupera evidencia para construir respuestas con fuentes.

Crear entorno local del proyecto:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
```

```bash
.venv/bin/python -m rag_sql_demo.app.ingest
.venv/bin/python -m rag_sql_demo.app.retrieve "¿Tienen disfraces para perros talla M?"
.venv/bin/python -m rag_sql_demo.app.answer "¿Cuál es el horario de atención?" --no-llm
.venv/bin/python -m rag_sql_demo.app.evals
```

UI en Streamlit:

```bash
.venv/bin/streamlit run rag_sql_demo/streamlit_app.py
```

Ollama es opcional para el primer approach. Si esta activo, se puede usar como generador local:

```bash
ollama pull gemma2
.venv/bin/python -m rag_sql_demo.app.answer "¿Cómo reservo un disfraz?" --model gemma2:latest
```

## Volumen Actual

- 10 categorias
- 200 productos
- 250 clientes
- 800 transacciones
- 1,000 consultas/leads
- 1,324 movimientos de inventario
- 1,580 lineas de transaccion
