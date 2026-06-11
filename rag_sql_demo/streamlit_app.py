from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from rag_sql_demo.app.answer import answer_question
from rag_sql_demo.app.db import DEFAULT_DB_PATH, connect
from rag_sql_demo.app.evals import DEFAULT_EVAL_PATH, run_evals
from rag_sql_demo.app.ingest import ingest_all
from rag_sql_demo.app.prompt import build_prompt
from rag_sql_demo.app.retrieve import search


SUGGESTED_MODELS = ["gemma2:latest", "gemma4:e2b", "llama3.2:3b", "qwen2.5:7b"]


def list_ollama_models() -> list[str]:
    try:
        result = subprocess.run(
            ["ollama", "list"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return []
    if result.returncode != 0:
        return []
    lines = result.stdout.splitlines()[1:]
    models = []
    for line in lines:
        parts = line.split()
        if parts:
            models.append(parts[0])
    return models


def db_stats(db_path: str) -> dict:
    conn = connect(db_path)
    stats = {"exists": Path(db_path).exists()}
    try:
        stats["rag_chunks"] = conn.execute("SELECT COUNT(*) FROM rag_chunks").fetchone()[0]
        stats["public_chunks"] = conn.execute("SELECT COUNT(*) FROM rag_chunks WHERE visibility_scope = 'public'").fetchone()[0]
        stats["by_type"] = [dict(row) for row in conn.execute("SELECT document_type, COUNT(*) AS count FROM rag_chunks GROUP BY document_type ORDER BY count DESC")]
        stats["fts_missing"] = conn.execute("SELECT COUNT(*) FROM rag_chunks c LEFT JOIN rag_chunks_fts f ON f.rowid = c.id WHERE f.rowid IS NULL").fetchone()[0]
        stats["orphan_fts"] = conn.execute("SELECT COUNT(*) FROM rag_chunks_fts f LEFT JOIN rag_chunks c ON c.id = f.rowid WHERE c.id IS NULL").fetchone()[0]
    except Exception as exc:  # RAG tables may not exist yet.
        stats["error"] = str(exc)
    finally:
        conn.close()
    return stats


def render_sources(sources: list[str]) -> None:
    if not sources:
        st.info("No se recuperaron fuentes.")
        return
    for source in sources:
        st.code(source, language=None)


def render_hits(hits: list[dict]) -> None:
    if not hits:
        st.info("No hay chunks recuperados.")
        return
    rows = []
    for hit in hits:
        rows.append(
            {
                "score": hit.get("score"),
                "source": f"{hit.get('source_table')}:{hit.get('source_pk')}",
                "type": hit.get("document_type"),
                "title": hit.get("title"),
                "snippet": hit.get("snippet"),
            }
        )
    st.dataframe(rows, use_container_width=True, hide_index=True)
    for idx, hit in enumerate(hits, start=1):
        source = f"{hit.get('source_table')}:{hit.get('source_pk')}"
        with st.expander(f"Chunk {idx}: {source} - {hit.get('title')}"):
            st.markdown("**Texto completo**")
            st.text(hit.get("chunk_text") or "")
            st.markdown("**Metadata**")
            try:
                st.json(json.loads(hit.get("metadata_json") or "{}"))
            except json.JSONDecodeError:
                st.code(hit.get("metadata_json") or "{}")


def chat_tab(db_path: str) -> None:
    st.subheader("Probar RAG SQL")
    detected = list_ollama_models()
    model_options = list(dict.fromkeys(detected + SUGGESTED_MODELS + ["custom"] ))

    col_a, col_b, col_c = st.columns([2, 1, 1])
    with col_a:
        question = st.text_input("Pregunta", value="¿Cómo reservo un disfraz?")
    with col_b:
        selected_model = st.selectbox("Modelo Ollama", model_options, index=0 if model_options else None)
    with col_c:
        top_k = st.slider("top_k", min_value=1, max_value=12, value=5)

    custom_model = ""
    if selected_model == "custom":
        custom_model = st.text_input("Modelo custom", value="gemma2:latest")
    model = custom_model.strip() or selected_model or "gemma2:latest"

    col_1, col_2 = st.columns(2)
    with col_1:
        use_llm = st.toggle("Usar LLM con Ollama", value=True)
    with col_2:
        show_prompt = st.toggle("Mostrar prompt", value=False)

    examples = [
        "¿Tienen disfraces para perros talla M?",
        "¿Cuál es el horario de atención?",
        "¿Cuál es el WhatsApp de Retazos?",
        "¿Cómo reservo un disfraz?",
        "¿Qué opciones tienen para Halloween?",
    ]
    example = st.selectbox("Ejemplos", [""] + examples)
    if example and not question:
        question = example

    if st.button("Preguntar", type="primary"):
        if not question.strip():
            st.warning("Escribe una pregunta.")
            return
        with st.spinner("Recuperando contexto y generando respuesta..."):
            result = answer_question(question, db_path=db_path, top_k=top_k, model=model, use_llm=use_llm)
            conn = connect(db_path)
            hits_rows = search(conn, question, top_k=top_k)
            prompt = build_prompt(question, hits_rows)
            conn.close()

        st.markdown("### Respuesta")
        st.write(result["answer"])
        st.caption(f"LLM usado: {'sí' if result['used_llm'] else 'no'} | Modelo: {model}")

        st.markdown("### Fuentes")
        render_sources(result["sources"][:top_k])

        st.markdown("### Chunks recuperados")
        render_hits(result["hits"])

        if show_prompt:
            with st.expander("Prompt enviado al LLM", expanded=False):
                st.code(prompt, language="text")


def admin_tab(db_path: str) -> None:
    st.subheader("Admin / Evals")

    st.markdown("### Estado de la base")
    stats = db_stats(db_path)
    st.caption(f"DB: `{db_path}`")
    if stats.get("error"):
        st.warning(f"Tablas RAG no disponibles todavía: {stats['error']}")
    else:
        col1, col2, col3 = st.columns(3)
        col1.metric("rag_chunks", stats["rag_chunks"])
        col2.metric("chunks públicos", stats["public_chunks"])
        fts_ok = stats["fts_missing"] == 0 and stats["orphan_fts"] == 0
        col3.metric("FTS sync", "OK" if fts_ok else "Revisar")
        st.dataframe(stats["by_type"], use_container_width=True, hide_index=True)
        if not fts_ok:
            st.error(f"FTS faltantes: {stats['fts_missing']} | FTS huérfanos: {stats['orphan_fts']}")

    st.markdown("### Reindexación")
    if st.button("Reindexar RAG", type="secondary"):
        with st.spinner("Reconstruyendo rag_chunks y rag_chunks_fts..."):
            conn = connect(db_path)
            counts = ingest_all(conn, reset=True)
            total = conn.execute("SELECT COUNT(*) FROM rag_chunks").fetchone()[0]
            conn.close()
        st.success("Reindexación completada")
        st.json({**counts, "rag_chunks": total})

    st.markdown("### Evals")
    eval_top_k = st.slider("Recall@K", min_value=1, max_value=12, value=5, key="eval_top_k")
    eval_path = st.text_input("Archivo de evals", value=str(DEFAULT_EVAL_PATH))
    if st.button("Ejecutar Recall@K"):
        with st.spinner("Ejecutando casos de evaluación..."):
            report = run_evals(db_path=db_path, eval_path=Path(eval_path), top_k=eval_top_k)
        st.metric(f"Recall@{report['top_k']}", f"{report['recall_at_k']:.2%}", f"{report['passed']}/{report['total']}")
        rows = []
        for item in report["results"]:
            rows.append(
                {
                    "ok": item["ok"],
                    "question": item["question"],
                    "expected_sources": ", ".join(item["expected_sources"]),
                    "retrieved_sources": ", ".join(item["sources"][:eval_top_k]),
                }
            )
        st.dataframe(rows, use_container_width=True, hide_index=True)

    st.markdown("### Ollama")
    if st.button("Detectar modelos Ollama"):
        models = list_ollama_models()
        if models:
            st.success(f"Modelos detectados: {len(models)}")
            st.write(models)
        else:
            st.warning("No se detectó Ollama o no hay modelos disponibles.")


def main() -> None:
    st.set_page_config(page_title="Retazos RAG SQL", page_icon="🔎", layout="wide")
    st.title("Retazos RAG SQL Demo")
    st.caption("SQLite + FTS5 sin embeddings, con Ollama opcional para generación.")

    with st.sidebar:
        st.header("Configuración")
        db_path = st.text_input("SQLite DB", value=str(DEFAULT_DB_PATH))
        st.markdown("### Comandos equivalentes")
        st.code(
            "python3 -m rag_sql_demo.app.ingest\n"
            "python3 -m rag_sql_demo.app.retrieve \"¿Tienen disfraces para perros?\"\n"
            "python3 -m rag_sql_demo.app.evals",
            language="bash",
        )
        st.markdown("### Approach")
        st.write("Primer approach: retrieval léxico con SQLite FTS5. No usa embeddings.")

    tab_chat, tab_admin = st.tabs(["Chat RAG", "Admin / Evals"])
    with tab_chat:
        chat_tab(db_path)
    with tab_admin:
        admin_tab(db_path)


if __name__ == "__main__":
    main()
