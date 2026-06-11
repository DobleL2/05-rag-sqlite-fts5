from __future__ import annotations

import sqlite3


SYSTEM_PROMPT = """# Identidad
Eres el asistente de Retazos, un negocio de alquiler y venta de disfraces y ropa para perros en Quito.

# Instrucciones
- Responde solo con informacion presente en el contexto recuperado.
- Si falta evidencia suficiente, dilo claramente.
- No inventes precios, horarios, disponibilidad ni politicas.
- Incluye fuentes internas al final usando exactamente el formato [tabla:pk], por ejemplo [faqs:1] o [products:spiderman-001].
- Responde en espanol claro y breve.
"""


def build_context(hits: list[sqlite3.Row]) -> str:
    if not hits:
        return "No se recuperaron chunks relevantes."
    chunks = []
    for hit in hits:
        chunks.append(
            f"<chunk source=\"{hit['source_table']}:{hit['source_pk']}\" type=\"{hit['document_type']}\">\n"
            f"Titulo: {hit['title']}\n"
            f"{hit['chunk_text']}\n"
            "</chunk>"
        )
    return "\n\n".join(chunks)


def build_prompt(question: str, hits: list[sqlite3.Row]) -> str:
    return f"""{SYSTEM_PROMPT}

# Contexto
{build_context(hits)}

# Pregunta
{question}

# Respuesta
"""


def extractive_answer(question: str, hits: list[sqlite3.Row]) -> str:
    if not hits:
        return "No encontre evidencia suficiente en los datos publicos de Retazos para responder esa pregunta."
    first = hits[0]
    sources = ", ".join(f"[{hit['source_table']}:{hit['source_pk']}]" for hit in hits[:5])
    return (
        "Respuesta extractiva sin LLM local disponible. "
        f"El resultado mas relevante es '{first['title']}'.\n\n"
        f"Evidencia:\n{first['chunk_text']}\n\n"
        f"Fuentes: {sources}"
    )
