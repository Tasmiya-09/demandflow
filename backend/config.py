import os

from dotenv import load_dotenv

load_dotenv()

REQUIRED_VARS = [
    "PG_HOST", "PG_PORT", "PG_DB", "PG_USER", "PG_PASSWORD",
    "CH_HOST", "CH_PORT", "CH_USER", "CH_PASSWORD", "CH_DB",
    "AIRFLOW_URL", "AIRFLOW_USER", "AIRFLOW_PASSWORD",
]


def _load_settings():
    missing = [name for name in REQUIRED_VARS if not os.getenv(name, "").strip()]
    if missing:
        raise RuntimeError(
            "Missing required environment variables: "
            + ", ".join(missing)
            + ". Check backend/.env."
        )

    settings = {name: os.environ[name].strip() for name in REQUIRED_VARS}

    for port_var in ("PG_PORT", "CH_PORT"):
        if not settings[port_var].isdigit():
            raise RuntimeError(f"{port_var} must be a number.")

    origins = os.getenv("CORS_ORIGINS", "http://localhost:5173")
    settings["CORS_ORIGINS"] = [o.strip() for o in origins.split(",") if o.strip()]

    settings["LLM_PROVIDER"] = os.getenv("LLM_PROVIDER", "ollama").strip()
    settings["OLLAMA_URL"] = os.getenv("OLLAMA_URL", "http://localhost:11434").strip()
    settings["LLM_MODEL"] = os.getenv("LLM_MODEL", "qwen2.5-coder:7b").strip()
    settings["EMBED_MODEL"] = os.getenv("EMBED_MODEL", "nomic-embed-text").strip()

    return settings


settings = _load_settings()