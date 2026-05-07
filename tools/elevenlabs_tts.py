"""
tools/elevenlabs_tts.py

CrewAI-compatible tool that converts an ad script to speech using
ElevenLabs' free-tier text-to-speech API and saves the MP3.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Type

import requests

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from config import settings
from utils import get_logger, retry

logger = get_logger("elevenlabs_tts")


class TTSInput(BaseModel):
    script_text: str = Field(description="The ad script text to convert to speech")
    output_filename: str = Field(
        default="voiceover.mp3",
        description="Output MP3 filename (saved in outputs/videos/)",
    )
    voice_id: str = Field(
        default_factory=lambda: settings.ELEVENLABS_VOICE_ID,
        description="ElevenLabs voice ID",
    )


class ElevenLabsTTSTool(BaseTool):
    name: str = "elevenlabs_tts"
    description: str = (
        "Converts ad script text to a realistic voiceover MP3 using ElevenLabs. "
        "Returns the path to the generated audio file."
    )
    args_schema: Type[BaseModel] = TTSInput

    def _run(
        self,
        script_text: str,
        output_filename: str = "voiceover.mp3",
        voice_id: str | None = None,
    ) -> str:
        voice_id = voice_id or settings.ELEVENLABS_VOICE_ID

        if not settings.ELEVENLABS_API_KEY:
            logger.warning("No ELEVENLABS_API_KEY – generating placeholder audio manifest.")
            return self._placeholder_manifest(script_text, output_filename)

        output_path = settings.VIDEOS_DIR / output_filename
        output_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            audio_bytes = self._synthesize(script_text, voice_id)
            output_path.write_bytes(audio_bytes)
            logger.info(f"[green]✓ Voiceover saved →[/] {output_path} "
                        f"({len(audio_bytes):,} bytes)")
            return json.dumps({"status": "success", "audio_path": str(output_path)})
        except Exception as exc:
            logger.error(f"ElevenLabs TTS failed: {exc}")
            return self._placeholder_manifest(script_text, output_filename)

    @retry(max_attempts=3, delay_seconds=2.0, exceptions=(requests.RequestException,))
    def _synthesize(self, text: str, voice_id: str) -> bytes:
        url = f"{settings.ELEVENLABS_BASE_URL}/text-to-speech/{voice_id}"
        headers = {
            "xi-api-key": settings.ELEVENLABS_API_KEY,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        }
        payload = {
            "text": text,
            "model_id": "eleven_monolingual_v1",  # free tier model
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.75,
            },
        }
        resp = requests.post(url, json=payload, headers=headers, timeout=60)
        if resp.status_code == 429:
            logger.warning("ElevenLabs rate limit – waiting 10s …")
            time.sleep(10)
            resp = requests.post(url, json=payload, headers=headers, timeout=60)
        resp.raise_for_status()
        return resp.content

    @staticmethod
    def _placeholder_manifest(script_text: str, filename: str) -> str:
        """Return a manifest so the next agent can still generate the Remotion config."""
        path = settings.VIDEOS_DIR / filename
        manifest = {
            "status": "placeholder",
            "note": "ElevenLabs API key not set – add ELEVENLABS_API_KEY to .env to generate real audio.",
            "audio_path": str(path),
            "script_text": script_text,
        }
        return json.dumps(manifest, indent=2)
