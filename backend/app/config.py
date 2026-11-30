"""Runtime settings. Every value has a safe default; nothing needs a .env file."""
import os

SUPPORTED_LANGS = ("hi", "mr", "hing", "en")

_ALIASES = {
    "hi": "hi", "hi-in": "hi", "hindi": "hi",
    "mr": "mr", "mr-in": "mr", "marathi": "mr",
    "en": "en", "en-in": "en", "english": "en",
    "hing": "hing", "hinglish": "hing", "hi-en": "hing", "hien": "hing",
}


def _env(name: str, default: str = "") -> str:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    return value.strip()


def _env_int(name: str, default: int, lo: int, hi: int) -> int:
    try:
        value = int(_env(name, str(default)))
    except ValueError:
        return default
    return max(lo, min(hi, value))


def norm_lang(code: str | None, fallback: str | None = None) -> str:
    key = (code or "").strip().lower()
    if key in _ALIASES:
        return _ALIASES[key]
    if fallback:
        return fallback
    return _ALIASES.get(_env("DEFAULT_LANGUAGE", "hi").lower(), "hi")


class _Settings:
    """Read lazily so tests can change the environment."""

    @property
    def ollama_url(self) -> str:
        return _env("OLLAMA_URL")

    @property
    def ollama_model(self) -> str:
        return _env("OLLAMA_MODEL", "llama3.2:1b")

    @property
    def whatsapp_number(self) -> str:
        return "".join(ch for ch in _env("WHATSAPP_NUMBER") if ch.isdigit())

    @property
    def default_language(self) -> str:
        return norm_lang(_env("DEFAULT_LANGUAGE", "hi"), "hi")

    @property
    def escalate_seconds(self) -> int:
        return _env_int("ESCALATE_SECONDS", 30, 1, 3600)

    @property
    def awake_seconds(self) -> int:
        return _env_int("AWAKE_SECONDS", 60, 1, 3600)

    @property
    def tz_offset_minutes(self) -> int:
        return _env_int("TZ_OFFSET_MINUTES", 330, -720, 840)  # IST by default

    @property
    def data_dir(self) -> str:
        return _env("DATA_DIR", "./data")

    @property
    def database_url(self) -> str:
        return _env("DATABASE_URL", "")

    @property
    def cors_origins(self) -> list[str]:
        raw = _env("CORS_ORIGINS", "*")
        return [o.strip() for o in raw.split(",") if o.strip()]

    @property
    def pairing_code(self) -> str:
        return _env("PAIRING_CODE", "")


settings = _Settings()
