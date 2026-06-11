from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from typing import Any


def stable_int_id(*parts: str) -> int:
    digest = hashlib.sha256("::".join(parts).encode("utf-8")).digest()
    return int.from_bytes(digest[:7], "big")


def checksum(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def dumps_json(value: dict[str, Any]) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def strip_accents(value: str) -> str:
    normalized = unicodedata.normalize("NFD", value)
    return "".join(ch for ch in normalized if unicodedata.category(ch) != "Mn")


def fts_query(question: str) -> str:
    normalized = strip_accents(question.lower())
    tokens = re.findall(r"[a-z0-9áéíóúñü]+", normalized)
    stopwords = {"el", "la", "los", "las", "un", "una", "unos", "unas", "de", "del", "para", "por", "con", "que", "hay", "tienen", "tiene", "quiero", "necesito", "me", "en", "y", "o", "a", "es", "son", "cual", "cuanto"}
    useful = [token for token in tokens if len(token) > 1 and token not in stopwords]
    if not useful:
        useful = tokens[:5]
    return " OR ".join(f'"{token}"' for token in useful[:8]) or '"retazos"'


def money(cents: int | None) -> str:
    if cents is None:
        return "No aplica"
    return f"${cents / 100:.2f}"
