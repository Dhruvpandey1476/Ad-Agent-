"""
tools/elevenlabs_tts.py

CrewAI-compatible tool that converts an ad script to speech.
Primary: ElevenLabs API.  Fallback: Google TTS (gTTS) - free, no API key.
"""
from __future__ import annotations

import json
import re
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
        "Converts ad script text to a realistic voiceover MP3. "
        "Uses ElevenLabs if available, otherwise falls back to Google TTS. "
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
        output_path = settings.VIDEOS_DIR / output_filename
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Clean script text - remove scene markers and visual directions
        clean_text = self._clean_script(script_text)

        # Try ElevenLabs first
        if settings.ELEVENLABS_API_KEY:
            try:
                audio_bytes = self._synthesize_elevenlabs(clean_text, voice_id)
                output_path.write_bytes(audio_bytes)
                print(f"[TTS] ElevenLabs voiceover saved -> {output_path} "
                      f"({len(audio_bytes):,} bytes)")
                return json.dumps({"status": "success", "audio_path": str(output_path)})
            except Exception as exc:
                print(f"[TTS] ElevenLabs failed: {exc}")
                print("[TTS] Falling back to Google TTS...")

        # Fallback: Google TTS (free, no API key needed)
        try:
            self._synthesize_gtts(clean_text, output_path)
            file_size = output_path.stat().st_size
            print(f"[TTS] Google TTS voiceover saved -> {output_path} "
                  f"({file_size:,} bytes)")
            return json.dumps({"status": "success", "audio_path": str(output_path)})
        except Exception as exc:
            print(f"[TTS] Google TTS also failed: {exc}")
            return json.dumps({
                "status": "error",
                "error": str(exc),
                "audio_path": str(output_path),
            })

    @staticmethod
    def _clean_script(text: str) -> str:
        """Remove [SCENE X] markers and (visual directions) from script."""
        text = re.sub(r"\[SCENE\s*\d+\]", "", text)
        text = re.sub(r"\([^)]+\)", "", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text

    @retry(max_attempts=2, delay_seconds=2.0, exceptions=(requests.RequestException,))
    def _synthesize_elevenlabs(self, text: str, voice_id: str) -> bytes:
        url = f"{settings.ELEVENLABS_BASE_URL}/text-to-speech/{voice_id}"
        headers = {
            "xi-api-key": settings.ELEVENLABS_API_KEY,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        }
        payload = {
            "text": text,
            "model_id": "eleven_flash_v2_5",
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.75,
            },
        }
        resp = requests.post(url, json=payload, headers=headers, timeout=60)
        if resp.status_code == 429:
            print("[TTS] ElevenLabs rate limit - waiting 10s...")
            time.sleep(10)
            resp = requests.post(url, json=payload, headers=headers, timeout=60)
        resp.raise_for_status()

        ct = resp.headers.get("content-type", "")
        if "audio" not in ct:
            raise RuntimeError(f"ElevenLabs returned non-audio response: {resp.text[:300]}")

        return resp.content

    @staticmethod
    def _synthesize_gtts(text: str, output_path: Path) -> None:
        """Generate speech using Google TTS (free, no API key)."""
        from gtts import gTTS

        tts = gTTS(text=text, lang="en", slow=False)
        tts.save(str(output_path))
