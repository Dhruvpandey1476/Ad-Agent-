"""Quick test: ElevenLabs TTS API"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))

from config import settings
import requests

print(f"API Key set: {bool(settings.ELEVENLABS_API_KEY)}")
print(f"API Key (first 10): {settings.ELEVENLABS_API_KEY[:10]}...")
print(f"Voice ID: {settings.ELEVENLABS_VOICE_ID}")
print(f"Base URL: {settings.ELEVENLABS_BASE_URL}")

url = f"{settings.ELEVENLABS_BASE_URL}/text-to-speech/{settings.ELEVENLABS_VOICE_ID}"
headers = {
    "xi-api-key": settings.ELEVENLABS_API_KEY,
    "Content-Type": "application/json",
    "Accept": "audio/mpeg",
}
payload = {
    "text": "Hello, this is a test of the CrowdWisdomTrading voiceover system.",
    "model_id": "eleven_flash_v2_5",
    "voice_settings": {"stability": 0.5, "similarity_boost": 0.75},
}

print("Calling ElevenLabs API...")
try:
    resp = requests.post(url, json=payload, headers=headers, timeout=30)
    print(f"Status: {resp.status_code}")
    ct = resp.headers.get("content-type", "unknown")
    print(f"Content-Type: {ct}")

    if resp.status_code == 200 and "audio" in ct:
        out_path = os.path.join("outputs", "videos", "voiceover.mp3")
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "wb") as f:
            f.write(resp.content)
        print(f"SUCCESS: Saved {len(resp.content):,} bytes -> {out_path}")
    else:
        body = resp.text[:500]
        print(f"FAILED: {body}")
except Exception as e:
    print(f"ERROR: {e}")
