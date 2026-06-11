from __future__ import annotations

import argparse

from app.answer import answer_question
from app.db import DEFAULT_DB_PATH


def main() -> None:
    parser = argparse.ArgumentParser(description="Interactive Retazos SQLite FTS5 RAG demo.")
    parser.add_argument("--db", default=str(DEFAULT_DB_PATH))
    parser.add_argument("--model", default="gemma2:latest")
    parser.add_argument("--no-llm", action="store_true")
    args = parser.parse_args()
    print("Retazos RAG SQL demo. Escribe 'salir' para terminar.")
    while True:
        question = input("Pregunta> ").strip()
        if question.lower() in {"salir", "exit", "quit"}:
            break
        if not question:
            continue
        result = answer_question(question, db_path=args.db, model=args.model, use_llm=not args.no_llm)
        print("\n" + result["answer"])
        print("\nFuentes:")
        for source in result["sources"][:5]:
            print(f"- {source}")
        print()


if __name__ == "__main__":
    main()
