from __future__ import annotations

import json
import urllib.error
import urllib.request


class OllamaUnavailable(RuntimeError):
    pass


def generate_with_ollama(prompt: str, model: str = "llama3.2:3b", base_url: str = "http://localhost:11434", timeout: int = 120) -> str:
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.2,
            "num_predict": 500,
        },
    }
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        f"{base_url.rstrip('/')}/api/generate",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise OllamaUnavailable(str(exc)) from exc
    text = body.get("response")
    if not text:
        raise OllamaUnavailable("Ollama returned an empty response")
    return text.strip()
