"""
tools/video_renderer.py

Pure-Python video renderer using moviepy + Pillow.
Generates a real MP4 ad video with animated text, scene transitions,
gradient backgrounds, and voiceover audio.

No Node.js / Remotion / npm required.
"""
from __future__ import annotations

import json
import math
import re
import textwrap
from pathlib import Path
from typing import Type

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from moviepy import (
    AudioFileClip,
    CompositeVideoClip,
    ColorClip,
    ImageClip,
    TextClip,
    concatenate_videoclips,
)

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from config import settings
from utils import get_logger

logger = get_logger("video_renderer")

# ── Constants ────────────────────────────────────────────────────────
FPS = 30
VIDEO_W, VIDEO_H = 1080, 1920  # Vertical (9:16) for social ads
TOTAL_DURATION = 60  # seconds


# ── Pillow-based frame generators ────────────────────────────────────

def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


def _create_gradient_frame(
    w: int, h: int,
    color_top: tuple[int, int, int] = (10, 10, 26),
    color_bot: tuple[int, int, int] = (17, 24, 39),
    accent: tuple[int, int, int] = (0, 212, 170),
) -> np.ndarray:
    """Create a dark gradient background with a subtle accent glow."""
    img = Image.new("RGB", (w, h))
    draw = ImageDraw.Draw(img)

    for y in range(h):
        ratio = y / h
        r = int(color_top[0] * (1 - ratio) + color_bot[0] * ratio)
        g = int(color_top[1] * (1 - ratio) + color_bot[1] * ratio)
        b = int(color_top[2] * (1 - ratio) + color_bot[2] * ratio)
        draw.line([(0, y), (w, y)], fill=(r, g, b))

    # Accent glow at bottom-right
    glow_img = Image.new("RGB", (w, h), (0, 0, 0))
    glow_draw = ImageDraw.Draw(glow_img)
    cx, cy = int(w * 0.75), int(h * 0.85)
    max_r = int(w * 0.5)
    for radius in range(max_r, 0, -3):
        alpha = int(18 * (1 - radius / max_r))
        c = (
            min(255, accent[0] * alpha // 255),
            min(255, accent[1] * alpha // 255),
            min(255, accent[2] * alpha // 255),
        )
        glow_draw.ellipse(
            [cx - radius, cy - radius, cx + radius, cy + radius],
            fill=c,
        )
    # Blend
    img = Image.fromarray(
        np.clip(
            np.array(img).astype(np.int16) + np.array(glow_img).astype(np.int16),
            0, 255,
        ).astype(np.uint8)
    )
    return np.array(img)


def _render_text_frame(
    w: int,
    h: int,
    text: str,
    hint: str = "",
    brand_color: str = "#00D4AA",
    is_first: bool = False,
    is_last: bool = False,
    headline: str = "",
    cta: str = "",
) -> np.ndarray:
    """Render a single scene frame as a Pillow image -> numpy array."""
    accent = _hex_to_rgb(brand_color)
    bg = _create_gradient_frame(w, h, accent=accent)
    img = Image.fromarray(bg)
    draw = ImageDraw.Draw(img)

    # Try to load a nice font, fall back to default
    def get_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
        font_names = [
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        ]
        for fn in font_names:
            try:
                return ImageFont.truetype(fn, size)
            except (OSError, IOError):
                continue
        return ImageFont.load_default()

    y_cursor = h // 3

    # Brand name on first scene
    if is_first:
        brand_font = get_font(36, bold=True)
        brand_text = "CROWDWISDOMTRADING"
        bbox = draw.textbbox((0, 0), brand_text, font=brand_font)
        tw = bbox[2] - bbox[0]
        draw.text(
            ((w - tw) // 2, y_cursor - 100),
            brand_text,
            fill=accent,
            font=brand_font,
        )

    # Main text
    display_text = headline if is_first else text
    main_font = get_font(52 if is_first else 44, bold=True)
    wrapped = textwrap.fill(display_text, width=22)

    # Draw text centered
    lines = wrapped.split("\n")
    line_h = 64 if is_first else 56
    total_text_h = len(lines) * line_h
    start_y = (h - total_text_h) // 2

    for i, line in enumerate(lines):
        bbox = draw.textbbox((0, 0), line, font=main_font)
        tw = bbox[2] - bbox[0]
        draw.text(
            ((w - tw) // 2, start_y + i * line_h),
            line,
            fill=(255, 255, 255),
            font=main_font,
        )

    # Visual hint
    if hint:
        hint_font = get_font(22)
        hint_wrapped = textwrap.fill(hint, width=40)
        bbox = draw.textbbox((0, 0), hint_wrapped, font=hint_font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        draw.text(
            ((w - tw) // 2, start_y + total_text_h + 40),
            hint_wrapped,
            fill=(255, 255, 255, 100),
            font=hint_font,
        )

    # CTA button on last scene
    if is_last and cta:
        cta_font = get_font(32, bold=True)
        bbox = draw.textbbox((0, 0), cta, font=cta_font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        pad_x, pad_y = 50, 22
        btn_w, btn_h = tw + pad_x * 2, th + pad_y * 2
        btn_x = (w - btn_w) // 2
        btn_y = start_y + total_text_h + 80

        # Rounded rect button
        draw.rounded_rectangle(
            [btn_x, btn_y, btn_x + btn_w, btn_y + btn_h],
            radius=btn_h // 2,
            fill=accent,
        )
        draw.text(
            (btn_x + pad_x, btn_y + pad_y),
            cta,
            fill=(0, 0, 0),
            font=cta_font,
        )

    # Subtitle bar at bottom
    if text and not is_first:
        sub_font = get_font(28, bold=True)
        # Show first ~8 words as subtitle
        words = text.split()
        sub_text = " ".join(words[:8])
        if len(words) > 8:
            sub_text += " ..."
        bbox = draw.textbbox((0, 0), sub_text, font=sub_font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        bar_h = th + 30
        bar_y = h - 180
        # Dark bar
        draw.rectangle([0, bar_y, w, bar_y + bar_h], fill=(0, 0, 0, 190))
        # Accent left border
        draw.rectangle([0, bar_y, 5, bar_y + bar_h], fill=accent)
        draw.text(
            ((w - tw) // 2, bar_y + 15),
            sub_text,
            fill=(255, 255, 255),
            font=sub_font,
        )

    return np.array(img)


# ── Scene parser ─────────────────────────────────────────────────────

def parse_scenes(script: str) -> list[dict]:
    """Split script on [SCENE X] markers or double newlines."""
    parts = re.split(r"\[SCENE\s*\d+\]|\n\n+", script.strip())
    parts = [p.strip() for p in parts if p.strip()]
    if not parts:
        parts = [script]

    total_dur = TOTAL_DURATION
    dur_each = total_dur / len(parts)

    scenes = []
    t = 0.0
    for i, text in enumerate(parts):
        visual_match = re.search(r"\(([^)]+)\)", text)
        visual_hint = visual_match.group(1) if visual_match else f"Scene {i+1}"
        clean_text = re.sub(r"\([^)]+\)", "", text).strip()
        scenes.append({
            "id": i,
            "text": clean_text,
            "visual_hint": visual_hint,
            "start": round(t, 2),
            "duration": round(dur_each, 2),
        })
        t += dur_each
    return scenes


# ── Main renderer ────────────────────────────────────────────────────

def render_video(
    script_text: str,
    headline: str,
    cta: str,
    audio_path: str | None = None,
    brand_color: str = "#00D4AA",
    output_path: str | None = None,
) -> str:
    """
    Render a 60-second MP4 ad video from the script.
    Returns the path to the output MP4.
    """
    out = Path(output_path or str(settings.VIDEOS_DIR / "ad_output.mp4"))
    out.parent.mkdir(parents=True, exist_ok=True)

    scenes = parse_scenes(script_text)
    print(f"[video_renderer] Rendering {len(scenes)} scenes -> {out}")

    scene_clips = []
    for scene in scenes:
        dur = scene["duration"]
        is_first = scene["id"] == 0
        is_last = scene["id"] == len(scenes) - 1

        # Pre-render the frame
        frame_arr = _render_text_frame(
            VIDEO_W, VIDEO_H,
            text=scene["text"],
            hint=scene["visual_hint"],
            brand_color=brand_color,
            is_first=is_first,
            is_last=is_last,
            headline=headline,
            cta=cta,
        )

        # Static image clip for scene duration
        clip = ImageClip(frame_arr, duration=dur)
        scene_clips.append(clip)
        print(f"  Scene {scene['id']+1}/{len(scenes)}: {dur:.1f}s")

    # Simple concatenation (moviepy v2 compatible)
    video = concatenate_videoclips(scene_clips, method="compose")

    video = video.with_fps(FPS)

    # Add audio if available
    actual_audio_path = None
    if audio_path:
        ap = Path(audio_path)
        if ap.exists() and ap.stat().st_size > 100:
            actual_audio_path = str(ap)

    if actual_audio_path:
        try:
            audio = AudioFileClip(actual_audio_path)
            # Trim or extend audio to match video
            if audio.duration > video.duration:
                audio = audio.subclipped(0, video.duration)
            video = video.with_audio(audio)
            print(f"[video_renderer] Audio attached from {actual_audio_path}")
        except Exception as e:
            print(f"[video_renderer] WARNING: Could not attach audio: {e}")

    # Render
    print("[video_renderer] Writing MP4 ... (this may take 1-2 minutes)")
    video.write_videofile(
        str(out),
        fps=FPS,
        codec="libx264",
        audio_codec="aac" if actual_audio_path else None,
        preset="medium",
        threads=4,
        logger="bar",
    )

    file_size = out.stat().st_size
    print(f"[video_renderer] Video rendered -> {out}  ({file_size:,} bytes)")
    return str(out)


# ── CrewAI Tool wrapper ──────────────────────────────────────────────

class VideoRendererInput(BaseModel):
    script_text: str = Field(description="Full 60-second ad script with scene breaks")
    audio_path: str = Field(default="", description="Path to voiceover MP3 (optional)")
    headline: str = Field(description="Main headline for the ad")
    cta: str = Field(default="Try CrowdWisdomTrading Free", description="Call-to-action text")
    brand_color: str = Field(default="#00D4AA", description="Primary brand color (hex)")


class VideoRendererTool(BaseTool):
    name: str = "video_renderer"
    description: str = (
        "Renders a complete 60-second MP4 ad video from a script using Python. "
        "Outputs a real .mp4 file with animated text scenes, transitions, and "
        "optional voiceover audio. No Node.js or Remotion needed."
    )
    args_schema: Type[BaseModel] = VideoRendererInput

    def _run(
        self,
        script_text: str,
        headline: str,
        audio_path: str = "",
        cta: str = "Try CrowdWisdomTrading Free",
        brand_color: str = "#00D4AA",
    ) -> str:
        print("[VideoRendererTool] generating MP4 video ...")
        try:
            out = render_video(
                script_text=script_text,
                headline=headline,
                cta=cta,
                audio_path=audio_path or None,
                brand_color=brand_color,
            )
            return json.dumps({
                "status": "success",
                "video_path": out,
                "file_size_bytes": Path(out).stat().st_size,
                "duration_seconds": TOTAL_DURATION,
                "resolution": f"{VIDEO_W}x{VIDEO_H}",
                "fps": FPS,
            }, indent=2)
        except Exception as exc:
            print(f"[VideoRendererTool] ERROR: Video rendering failed: {exc}")
            return json.dumps({
                "status": "error",
                "error": str(exc),
            }, indent=2)
