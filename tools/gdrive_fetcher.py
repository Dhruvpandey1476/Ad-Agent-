"""
tools/gdrive_fetcher.py

CrewAI-compatible tool that fetches company/product data from a
Google Drive file (Docs, Sheets, or plain text) using the Drive API.
Falls back to public URL download if no credentials are provided.
"""
from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Optional, Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from config import settings
from utils import get_logger, retry

logger = get_logger("gdrive_fetcher")


# ── Input schema ──────────────────────────────────────────────────────

class GDriveFetchInput(BaseModel):
    file_id: str = Field(
        default_factory=lambda: settings.GDRIVE_FILE_ID,
        description="Google Drive file ID to fetch",
    )


# ── Tool ──────────────────────────────────────────────────────────────

class GDriveFetcherTool(BaseTool):
    name: str = "gdrive_fetcher"
    description: str = (
        "Fetches company and product data from a Google Drive document. "
        "Returns the full text content of the document for use in ad script creation."
    )
    args_schema: Type[BaseModel] = GDriveFetchInput

    def _run(self, file_id: str | None = None) -> str:
        file_id = file_id or settings.GDRIVE_FILE_ID

        if not file_id:
            logger.warning("No GDRIVE_FILE_ID set – using built-in CrowdWisdomTrading profile.")
            return self._default_company_profile()

        creds_path = Path(settings.GDRIVE_CREDENTIALS_PATH)

        if creds_path.exists():
            try:
                return self._fetch_with_api(file_id, creds_path)
            except Exception as exc:
                logger.warning(f"Drive API fetch failed ({exc}), falling back to export URL")

        # Fallback: public export URL (works if file is shared publicly)
        try:
            return self._fetch_public_export(file_id)
        except Exception as exc:
            logger.error(f"Public export also failed: {exc}")
            logger.info("Using default company profile.")
            return self._default_company_profile()

    @retry(max_attempts=3, delay_seconds=2.0)
    def _fetch_with_api(self, file_id: str, creds_path: Path) -> str:
        """Fetch via Google Drive API with service account or OAuth credentials."""
        from google.oauth2 import service_account
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaIoBaseDownload

        SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]
        credentials = service_account.Credentials.from_service_account_file(
            str(creds_path), scopes=SCOPES
        )
        service = build("drive", "v3", credentials=credentials)

        # Check mime type first
        meta = service.files().get(fileId=file_id, fields="mimeType,name").execute()
        mime = meta.get("mimeType", "")
        logger.info(f"Drive file '{meta.get('name')}' | mime: {mime}")

        if mime == "application/vnd.google-apps.document":
            # Export Google Doc as plain text
            response = service.files().export(fileId=file_id, mimeType="text/plain").execute()
            return response.decode("utf-8") if isinstance(response, bytes) else str(response)

        elif mime == "application/vnd.google-apps.spreadsheet":
            # Export Google Sheets as CSV
            response = service.files().export(fileId=file_id, mimeType="text/csv").execute()
            return response.decode("utf-8") if isinstance(response, bytes) else str(response)

        else:
            # Binary / plain file – download directly
            request = service.files().get_media(fileId=file_id)
            buf = io.BytesIO()
            downloader = MediaIoBaseDownload(buf, request)
            done = False
            while not done:
                _, done = downloader.next_chunk()
            return buf.getvalue().decode("utf-8", errors="replace")

    @retry(max_attempts=2, delay_seconds=1.0)
    def _fetch_public_export(self, file_id: str) -> str:
        import requests
        export_url = f"https://docs.google.com/document/d/{file_id}/export?format=txt"
        resp = requests.get(export_url, timeout=15)
        resp.raise_for_status()
        return resp.text

    @staticmethod
    def _default_company_profile() -> str:
        """
        Hardcoded CrowdWisdomTrading profile used as fallback when no
        Google Drive file is configured.  Replace / expand with real data.
        """
        return """
# CrowdWisdomTrading – Company & Product Profile

## Product: CrowdWisdom Trading Signals Platform

### What We Do
CrowdWisdomTrading aggregates buy/sell signals from a curated community of
professional traders and market analysts. Members get real-time alerts on
high-conviction stock, options, and crypto trades before the crowd moves.

### Core Value Proposition
- Real-time trade alerts sent via SMS, email, and push notification
- Verified track record: average 23% ROI on recommended trades (last 12 months)
- Community of 50,000+ traders sharing insights in real-time
- Works for complete beginners and experienced investors alike

### Target Audience
- Retail investors aged 25-55 frustrated with average market returns
- Busy professionals who lack time to research stocks all day
- People burned by bad financial advice looking for a trusted signal source
- Aspiring day traders who want to learn from the crowd

### Key Pain Points We Solve
1. "I miss trades because I don't watch the market all day"
2. "I don't know which stocks to buy or when"
3. "I've lost money following bad tips from social media"
4. "Professional trading advice is too expensive"

### Pricing
- Free tier: 3 delayed signals per week
- Pro ($49/mo): Unlimited real-time signals + community access
- Elite ($97/mo): Pro + personal coaching + exclusive picks

### Unique Differentiators
- Crowd wisdom model: no single guru – aggregated intelligence
- Transparent track record publicly available
- 7-day free trial, cancel anytime

### Tone & Brand Voice
Confident but not arrogant. Empowering. Data-driven. Community-first.
"""
