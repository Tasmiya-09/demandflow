import httpx

from config import settings


def generate(system: str, prompt: str) -> str:
    provider = settings["LLM_PROVIDER"]
    if provider == "ollama":
        return _ollama(system, prompt)
    raise RuntimeError(f"Unsupported LLM_PROVIDER: {provider}")


def _ollama(system: str, prompt: str) -> str:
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