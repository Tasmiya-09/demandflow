import httpx

from config import settings


def generate(system: str, prompt: str) -> str:
    provider = settings["LLM_PROVIDER"]
    if provider == "ollama":
        return _ollama_chat(system, prompt)
    raise RuntimeError(f"Unsupported LLM_PROVIDER: {provider}")


def embed(texts: list[str]) -> list[list[float]]:
    provider = settings["LLM_PROVIDER"]
    if provider == "ollama":
        return _ollama_embed(texts)
    raise RuntimeError(f"Unsupported LLM_PROVIDER: {provider}")


def _ollama_chat(system: str, prompt: str) -> str:
    resp = httpx.post(
        f"{settings['OLLAMA_URL']}/api/chat",
        json={
            "model": settings["LLM_MODEL"],
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "stream": False,
            "options": {"temperature": 0},
        },
        timeout=120,
    )
    resp.raise_for_status()
    return resp.json()["message"]["content"]


def _ollama_embed(texts: list[str]) -> list[list[float]]:
    resp = httpx.post(
        f"{settings['OLLAMA_URL']}/api/embed",
        json={"model": settings["EMBED_MODEL"], "input": texts},
        timeout=120,
    )
    resp.raise_for_status()
    return resp.json()["embeddings"]