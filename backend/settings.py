"""Runtime settings read from environment variables."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

# Fail closed: anything not explicitly staging/development behaves as production.
APP_ENV = os.environ.get("APP_ENV", "production").lower()


def is_production() -> bool:
    return APP_ENV not in ("staging", "development")


def site_indexing_enabled() -> bool:
    """Site-wide switch. While false, every page is noindex regardless of city settings."""
    return os.environ.get("SITE_INDEXING_ENABLED", "false").lower() == "true"


def operator_name() -> str:
    """Who answers the driver. One name, so no two screens introduce a different person."""
    return (os.environ.get("OPERATOR_NAME") or "Sam").strip() or "Sam"


def reply_promise() -> str:
    """The one promise the site makes about us rather than about a shop.

    A driver who has just been told "we'll come back to you" needs to know that a person, not a queue,
    is on the other end and roughly how long it takes. Said in one place so the offer card, the ask
    and the confirmation cannot promise three different speeds. It is never a promise about stock or
    a slot: the hours are the desk's, not the shop's.
    """
    return f"{operator_name()} answers these personally, usually within the hour, 9am-6pm."
