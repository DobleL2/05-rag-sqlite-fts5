# Retazos RAG SQL Demo

Implementa el primer approach de `rag-sql.md`: SQLite + FTS5 sin embeddings.

## Flujo

1. Lee datos publicos desde `retazos.sqlite`.
2. Construye documentos logicos en `rag_chunks`.
3. Indexa con `rag_chunks_fts` usando FTS5.
4. Recupera chunks con `MATCH + bm25()`.
5. Arma un prompt con fuentes.
6. Usa Ollama si esta disponible o fallback extractivo si no lo esta.

## Arquitectura

```mermaid
flowchart LR
    A["retazos.sqlite<br/>schema operacional"] --> B["ingest.py<br/>proyección pública"]
    B --> C["rag_chunks<br/>documentos lógicos"]
    C --> D["rag_chunks_fts<br/>SQLite FTS5"]
    E["Pregunta"] --> F["fts_query()<br/>query segura"]
    F --> G["retrieve.py<br/>MATCH + bm25"]
    D --> G
    G --> H["Top-k chunks<br/>source ids"]
    H --> I["prompt.py<br/>contexto + reglas"]
    I --> J{"LLM habilitado"}
    J -->|sí| K["Ollama<br/>generación"]
    J -->|no / error| L["fallback extractivo"]
    K --> M["Respuesta con fuentes"]
    L --> M
    N["Streamlit / CLI / Notebooks"] --> E
```

El primer approach no usa embeddings. La precisión depende de que los documentos contengan las palabras, tags y atributos que los usuarios probablemente consultarán.

## Comandos

Desde la raiz del workshop:

```bash
.venv/bin/python -m rag_sql_demo.app.ingest
.venv/bin/python -m rag_sql_demo.app.retrieve "¿Tienen disfraces para perros talla M?"
.venv/bin/python -m rag_sql_demo.app.answer "¿Cuál es el horario de atención?" --no-llm
.venv/bin/python -m rag_sql_demo.app.evals
```

## UI Streamlit

Instala dependencias y abre la interfaz:

```bash
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/streamlit run rag_sql_demo/streamlit_app.py
```

La UI incluye:

- `Chat RAG`: preguntas, selector de modelo Ollama, top-k, fuentes, chunks y prompt.
- `Admin / Evals`: estado de la DB, reindexacion RAG, Recall@K y deteccion de modelos Ollama.

Para usar Ollama:

```bash
ollama pull gemma2
.venv/bin/python -m rag_sql_demo.app.answer "¿Cómo reservo un disfraz?" --model gemma2:latest
```

Modelos sugeridos:

- `gemma2:latest`: disponible localmente en este entorno y probado con el demo.
- `gemma4:e2b`: disponible localmente en este entorno.
- `llama3.2:3b`: rapido para demos si se descarga.
- `qwen2.5:7b`: buena calidad en espanol si se descarga y la maquina lo soporta.

## Notas

Este approach no usa embeddings. Si fallan sinonimos o parafrasis, el siguiente paso pedagogico es SQLite FTS5 + embeddings locales con Ollama.
