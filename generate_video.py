#!/usr/bin/env python3
"""
generate_video.py - Direct MP4 video generator
===============================================
Bypasses Agent 4 LLM entirely. Reads the ad script from outputs/scripts/
and produces a real MP4 video file at outputs/videos/ad_output.mp4.

Usage:
    python generate_video.py
    python generate_video.py --no-audio    # skip voiceover
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

# Force UTF-8 output on Windows
os.environ.setdefault("PYTHONIOENCODING", "utf-8")

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from config import settings
from tools.elevenlabs_tts import ElevenLabsTTSTool
from tools.video_renderer import render_video

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate MP4 ad video")
    parser.add_argument("--no-audio", action="store_true", help="Skip ElevenLabs voiceover")
    parser.add_argument("--script", type=str, default=None, help="Path to ad_script.json")
    args = parser.parse_args()

    print("="*60)
    print("  CrowdWisdomTrading - Video Generator")
    print("  Generating real MP4 video from ad script ...")
    print("="*60)

    # ── 1. Load script ────────────────────────────────────────────
    script_path = Path(args.script) if args.script else settings.SCRIPTS_DIR / "ad_script.json"

    if not script_path.exists():
        print(f"Script not found: {script_path}")
        print("Using demo script ...")
        script_data = {
            "headline": "Stop Guessing. Start Winning.",
            "cta": "Try Free for 7 Days",
            "script": (
                "[SCENE 1] Are you watching the market while you should be living your life? "
                "(Close-up of stressed person checking phone)\n\n"
                "[SCENE 2] Most retail investors lose money not because the market is rigged, "
                "but because they're trading alone. Without a signal. Without a community. "
                "(Montage of red portfolio screens)\n\n"
                "[SCENE 3] CrowdWisdomTrading changes that. Real-time alerts from 50,000 verified "
                "traders, sent straight to your phone. "
                "(App notification appearing on phone)\n\n"
                "[SCENE 4] Our members averaged 23% ROI last year. That's not luck. "
                "That's the crowd working for you. "
                "(Testimonial text overlay, green portfolio chart)\n\n"
                "[SCENE 5] Imagine getting a trade alert, acting on it in 30 seconds, "
                "and watching your portfolio grow while you get on with your day. "
                "(Person relaxed at coffee shop, glancing at phone)\n\n"
                "[SCENE 6] Start your free 7-day trial now. No credit card required. "
                "Join the crowd that's already winning. "
                "(Logo and CTA button)"
            ),
            "word_count": 148,
            "estimated_duration_seconds": 59,
        }
    else:
        with open(script_path, "r", encoding="utf-8") as f:
            script_data = json.load(f)

    headline = script_data["headline"]
    cta = script_data["cta"]
    script_text = script_data["script"]

    print(f"  [OK] Script loaded: {headline}")
    print(f"    CTA: {cta}")
    print(f"    Words: {script_data.get('word_count', len(script_text.split()))}")

    # ── 2. Generate voiceover ─────────────────────────────────────
    audio_path = None
    if not args.no_audio:
        print("\n>> Step 1/2: Generating voiceover with ElevenLabs ...")
        tts_tool = ElevenLabsTTSTool()
        tts_result = tts_tool._run(
            script_text=script_text,
            output_filename="voiceover.mp3",
        )
        tts_output = json.loads(tts_result)
        audio_path = tts_output.get("audio_path", "")
        status = tts_output.get("status", "unknown")

        if status == "success":
            print(f"  [OK] Voiceover saved -> {audio_path}")
        else:
            print(f"  [WARN] Voiceover: {status} (video will be silent)")
            if audio_path and Path(audio_path).exists() and Path(audio_path).stat().st_size > 100:
                print(f"  [OK] Audio file found at {audio_path}")
            else:
                audio_path = None
    else:
        print("\n>> Step 1/2: Skipping voiceover (--no-audio)")

    # ── 3. Render video ───────────────────────────────────────────
    print("\n>> Step 2/2: Rendering MP4 video ...")
    print("  This may take 1-2 minutes ...\n")

    output_mp4 = str(settings.VIDEOS_DIR / "ad_output.mp4")

    video_path = render_video(
        script_text=script_text,
        headline=headline,
        cta=cta,
        audio_path=audio_path,
        brand_color="#00D4AA",
        output_path=output_mp4,
    )

    file_size = Path(video_path).stat().st_size
    size_mb = file_size / (1024 * 1024)

    print("\n" + "="*60)
    print("  VIDEO GENERATED SUCCESSFULLY!")
    print("="*60)
    print(f"  Output:     {video_path}")
    print(f"  Size:       {size_mb:.1f} MB")
    print(f"  Duration:   60 seconds")
    print(f"  Resolution: 1080x1920 (9:16 vertical)")
    print(f"  FPS:        30")
    print(f"  Audio:      {'Yes' if audio_path else 'Silent'}")
    print(f"\n  Open with any video player to preview.")
    print("="*60)


if __name__ == "__main__":
    main()
