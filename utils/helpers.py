"""
utils/helpers.py
Shared helper utilities: retry decorator, JSON persistence, date helpers.
"""
from __future__ import annotations

import json
import time
import functools
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, TypeVar

from utils.logger import get_logger

logger = get_logger("helpers")
F = TypeVar("F", bound=Callable[..., Any])


# ── Retry decorator ──────────────────────────────────────────────────

def retry(
    max_attempts: int = 3,
    delay_seconds: float = 2.0,
    backoff: float = 2.0,
    exceptions: tuple[type[Exception], ...] = (Exception,),
):
    """Decorator: retry a function up to *max_attempts* times with exponential back-off."""
    def decorator(func: F) -> F:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            attempt = 0
            wait = delay_seconds
            while attempt < max_attempts:
                try:
                    return func(*args, **kwargs)
                except exceptions as exc:
                    attempt += 1
                    if attempt >= max_attempts:
                        logger.error(
                            f"[bold red]{func.__name__} failed after {max_attempts} attempts:[/] {exc}"
                        )
                        raise
                    logger.warning(
                        f"[yellow]{func.__name__} attempt {attempt}/{max_attempts} failed "
                        f"({exc}). Retrying in {wait:.1f}s…[/]"
                    )
                    time.sleep(wait)
                    wait *= backoff
        return wrapper  # type: ignore[return-value]
    return decorator


# ── JSON helpers ─────────────────────────────────────────────────────

def save_json(data: Any, path: Path | str, indent: int = 2) -> Path:
    """Persist *data* as JSON. Returns the resolved path."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=indent, ensure_ascii=False, default=str)
    logger.info(f"[green]Saved JSON →[/] {path}")
    return path


def load_json(path: Path | str) -> Any:
    """Load JSON from *path*."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"JSON file not found: {path}")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ── Date helpers ─────────────────────────────────────────────────────

def utc_now() -> datetime:
    return datetime.now(tz=timezone.utc)


def days_ago(n: int) -> datetime:
    return utc_now() - timedelta(days=n)


def iso_date(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d")
