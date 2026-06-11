from __future__ import annotations

import argparse
import json
from collections.abc import Iterable
from pathlib import Path

from .db import DEFAULT_DB_PATH, connect
from .retrieve import search


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_EVAL_PATH = PROJECT_ROOT / "rag_sql_demo" / "eval" / "questions.jsonl"


def load_cases(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def source_matches(source: str, expected: str) -> bool:
    return source == expected or source.startswith(expected)


def run_evals(db_path: str = str(DEFAULT_DB_PATH), eval_path: Path = DEFAULT_EVAL_PATH, top_k: int = 5) -> dict:
    conn = connect(db_path)
    cases = load_cases(eval_path)
    results = []
    hits_at_k = 0
    for case in cases:
        hits = search(conn, case["question"], top_k=top_k)
        sources = [f"{hit['source_table']}:{hit['source_pk']}" for hit in hits]
        expected = case["expected_sources"]
        ok = any(source_matches(source, exp) for source in sources for exp in expected)
        hits_at_k += int(ok)
        results.append({"question": case["question"], "ok": ok, "sources": sources, "expected_sources": expected})
    conn.close()
    return {"total": len(cases), "passed": hits_at_k, "recall_at_k": hits_at_k / len(cases), "top_k": top_k, "results": results}


def main(argv: Iterable[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Run simple Recall@K checks for Retazos RAG retrieval.")
    parser.add_argument("--db", default=str(DEFAULT_DB_PATH))
    parser.add_argument("--eval", default=str(DEFAULT_EVAL_PATH))
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args(argv)
    report = run_evals(args.db, Path(args.eval), args.top_k)
    print(f"Recall@{report['top_k']}: {report['passed']}/{report['total']} = {report['recall_at_k']:.2%}")
    for result in report["results"]:
        status = "PASS" if result["ok"] else "FAIL"
        print(f"{status} | {result['question']}")
        if not result["ok"]:
            print(f"  expected: {result['expected_sources']}")
            print(f"  got: {result['sources'][:5]}")


if __name__ == "__main__":
    main()
