from __future__ import annotations

import argparse
from collections.abc import Iterable

from .db import DEFAULT_DB_PATH, connect
from .llm import OllamaUnavailable, generate_with_ollama
from .prompt import build_prompt, extractive_answer
from .retrieve import search


def answer_question(
    question: str,
    *,
    db_path: str = str(DEFAULT_DB_PATH),
    top_k: int = 8,
    model: str = "gemma2:latest",
    use_llm: bool = True,
) -> dict:
    conn = connect(db_path)
    hits = search(conn, question, top_k=top_k)
    conn.close()
    prompt = build_prompt(question, hits)
    used_llm = False
    if use_llm:
        try:
            text = generate_with_ollama(prompt, model=model)
            used_llm = True
        except OllamaUnavailable:
            text = extractive_answer(question, hits)
    else:
        text = extractive_answer(question, hits)
    return {
        "question": question,
        "answer": text,
        "used_llm": used_llm,
        "sources": [f"{hit['source_table']}:{hit['source_pk']}" for hit in hits],
        "hits": [dict(hit) for hit in hits],
    }


def main(argv: Iterable[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Answer a question with Retazos SQLite FTS5 RAG.")
    parser.add_argument("question")
    parser.add_argument("--db", default=str(DEFAULT_DB_PATH))
    parser.add_argument("--top-k", type=int, default=8)
    parser.add_argument("--model", default="gemma2:latest")
    parser.add_argument("--no-llm", action="store_true", help="Use extractive fallback without calling Ollama")
    args = parser.parse_args(argv)
    result = answer_question(args.question, db_path=args.db, top_k=args.top_k, model=args.model, use_llm=not args.no_llm)
    print(result["answer"])
    print("\nFuentes:")
    for source in result["sources"][: args.top_k]:
        print(f"- {source}")
    print(f"\nLLM usado: {'si' if result['used_llm'] else 'no'}")


if __name__ == "__main__":
    main()
