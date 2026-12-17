"""What Masir refuses to start with when ``ENVIRONMENT=production``: settings that are missing, local or an example."""

import logging
import os
from collections.abc import Mapping

from sqlalchemy.exc import ArgumentError

from masir_api.database import database_url


def in_production() -> bool:
    return os.environ.get("ENVIRONMENT") == "production"


def _password_is_real() -> bool:
    try:
        url = database_url()
    except (ArgumentError, ValueError):
        return False
    return bool(url.password) and url.password != url.username


def unfit(env: Mapping[str, str]) -> list[str]:
    """The names of the settings to change, never their values."""
    wrong = [] if _password_is_real() else ["DATABASE_URL"]
    public = ("CORE_ISSUER", "MASIR_WEB_URL", "MASIR_API_URL")
    wrong += [name for name in public if not env.get(name, "").startswith("https://")]
    wrong += [name for name in ("CORE_API_URL", "KAFKA_BOOTSTRAP") if not env.get(name)]
    secret = env.get("CORE_CLIENT_SECRET", "")
    if len(secret) < 16 or secret.endswith("dev-secret"):
        wrong.append("CORE_CLIENT_SECRET")
    if env.get("LOG_LEVEL", "INFO").upper() == "DEBUG":
        wrong.append("LOG_LEVEL")
    return wrong


def start(log_format: str = logging.BASIC_FORMAT) -> None:
    """The first thing every process does."""
    logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"), format=log_format)
    logging.getLogger("httpx").setLevel(logging.WARNING)  # its lines hold addresses with the ids of people
    if in_production() and (wrong := unfit(os.environ)):
        raise SystemExit(f"Not fit for production, set: {', '.join(wrong)}")
