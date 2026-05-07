"""
config/settings.py
Central configuration – loads .env and exposes typed settings.
"""
from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root (two levels up from this file)
_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_ROOT / ".env")


class Settings:
    # ── LLM ──────────────────────────────────────────────────────────
    OPENROUTER_API_KEY: str = os.environ.get("OPENROUTER_API_KEY", "")
    # Free model on OpenRouter – swap to any other free model if desired
    OPENROUTER_MODEL: str = os.environ.get(
        "OPENROUTER_MODEL", "meta-llama/llama-3.1-8b-instruct:free"
    )
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"

    # ── Apify ─────────────────────────────────────────────────────────
    APIFY_API_TOKEN: str = os.environ.get("APIFY_API_TOKEN", "")

    # ── Google Drive ──────────────────────────────────────────────────
    GDRIVE_CREDENTIALS_PATH: str = os.environ.get(
        "GDRIVE_CREDENTIALS_PATH", "config/gdrive_credentials.json"
    )
    GDRIVE_FILE_ID: str = os.environ.get("GDRIVE_FILE_ID", "")

    # ── ElevenLabs ────────────────────────────────────────────────────
    ELEVENLABS_API_KEY: str = os.environ.get("ELEVENLABS_API_KEY", "")
    ELEVENLABS_VOICE_ID: str = os.environ.get(
        "ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM"
    )
    ELEVENLABS_BASE_URL: str = "https://api.elevenlabs.io/v1"

    # ── Paths ─────────────────────────────────────────────────────────
    ROOT_DIR: Path = _ROOT
    OUTPUT_DIR: Path = _ROOT / os.environ.get("OUTPUT_DIR", "outputs")
    ADS_JSON_DIR: Path = OUTPUT_DIR / "ads_json"
    SCRIPTS_DIR: Path = OUTPUT_DIR / "scripts"
    VIDEOS_DIR: Path = OUTPUT_DIR / "videos"

    # ── Target ────────────────────────────────────────────────────────
    TARGET_DOMAIN: str = "crowdwisdomtrading.com"
    NICHE_KEYWORDS: list[str] = [
        "trading signals",
        "stock market alerts",
        "crowd wisdom trading",
        "options trading",
        "stock picks",
        "day trading",
        "swing trading",
        "investment alerts",
    ]
    AD_LOOKBACK_DAYS: int = 30

    def validate(self) -> None:
        """Raise ValueError for any missing required keys."""
        required = {
            "OPENROUTER_API_KEY": self.OPENROUTER_API_KEY,
            "APIFY_API_TOKEN": self.APIFY_API_TOKEN,
        }
        missing = [k for k, v in required.items() if not v]
        if missing:
            raise ValueError(
                f"Missing required environment variables: {', '.join(missing)}\n"
                "Copy .env.example → .env and fill in your keys."
            )

    def ensure_output_dirs(self) -> None:
        for d in (self.ADS_JSON_DIR, self.SCRIPTS_DIR, self.VIDEOS_DIR):
            d.mkdir(parents=True, exist_ok=True)


settings = Settings()
