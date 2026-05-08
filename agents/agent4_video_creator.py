"""
agents/agent4_video_creator.py

Agent 4 – Video Production Orchestrator
Loads the ad script, generates the ElevenLabs voiceover, and renders
a real MP4 video using moviepy (pure Python – no Node.js needed).
"""
from __future__ import annotations

import json
from pathlib import Path

from crewai import Agent, Task
from crewai.llm import LLM
from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from config import settings
from tools import ElevenLabsTTSTool, VideoRendererTool
from utils import get_logger, load_json

logger = get_logger("agent4")


# ── Inline tool: load ad script ───────────────────────────────────────

class LoadScriptInput(BaseModel):
    file_path: str = Field(
        default_factory=lambda: str(settings.SCRIPTS_DIR / "ad_script.json")
    )


class LoadScriptTool(BaseTool):
    name: str = "load_ad_script"
    description: str = "Loads the ad script JSON produced by Agent 3."
    args_schema: type[BaseModel] = LoadScriptInput

    def _run(self, file_path: str | None = None) -> str:
        path = Path(file_path or str(settings.SCRIPTS_DIR / "ad_script.json"))
        try:
            return json.dumps(load_json(path), indent=2)
        except FileNotFoundError:
            logger.warning("Script file not found – using demo script.")
            return json.dumps(DEMO_SCRIPT, indent=2)


# ── Agent & Task ──────────────────────────────────────────────────────

def build_agent() -> Agent:
    llm = LLM(
        model="openrouter/meta-llama/llama-3.1-8b-instruct",
        api_key=settings.OPENROUTER_API_KEY,
        api_base=settings.OPENROUTER_BASE_URL,
    )
    
    return Agent(
        role="Video Production Director",
        goal=(
            "Produce a professional 60-second video ad for CrowdWisdomTrading by: "
            "(1) generating a voiceover with ElevenLabs, "
            "(2) rendering a real MP4 video with animated text, transitions, and voiceover."
        ),
        backstory=(
            "You are a creative director with expertise in short-form video advertising. "
            "You bridge the gap between copywriting and video production, knowing exactly "
            "how to translate a script into a visually compelling ad. You use Python-based "
            "video rendering to produce broadcast-ready MP4 files."
        ),
        tools=[
            LoadScriptTool(),
            ElevenLabsTTSTool(),
            VideoRendererTool(),
        ],
        llm=llm,
        verbose=True,
        allow_delegation=False,
        max_iter=3,
    )


def build_task(agent: Agent, agent3_output: str = "") -> Task:
    return Task(
        description=(
            "Produce the final 60-second video ad assets for CrowdWisdomTrading.\n\n"
            "CRITICAL: Use tools ONLY in this EXACT sequence. Do NOT reuse the same action input.\n\n"
            "Step 1: Load the ad script\n"
            "  Tool: load_ad_script\n"
            "  Input: {\"file_path\": \"outputs/scripts/ad_script.json\"}\n"
            "  Extract: script text, headline, CTA\n\n"
            "Step 2: Generate voiceover MP3\n"
            "  Tool: elevenlabs_tts\n"
            "  Input: {\"script_text\": \"[the full script]\", \"output_filename\": \"voiceover.mp3\"}\n"
            "  Note: This produces outputs/videos/voiceover.mp3\n\n"
            "Step 3: Render the MP4 video\n"
            "  Tool: video_renderer\n"
            "  Input: {\"script_text\": \"[the script]\", \"audio_path\": \"outputs/videos/voiceover.mp3\", \"headline\": \"[headline]\", \"cta\": \"[cta]\", \"brand_color\": \"#00D4AA\"}\n"
            "  Expected output: Real MP4 video at outputs/videos/ad_output.mp4\n\n"
            "IMPORTANT:\n"
            "- If any tool fails, STILL continue with demo/placeholder data\n"
            "- Never repeat the exact same action input twice\n"
            "- Always use full file paths starting with 'outputs/'\n"
            "- Output a final summary of created files"
        ),
        expected_output=(
            "Confirmation that the voiceover MP3 was generated (or placeholder created) and "
            "the MP4 video was rendered. Include the video file path, file size, "
            "and a list of all files created."
        ),
        agent=agent,
        output_file=str(settings.VIDEOS_DIR / "agent4_report.txt"),
    )


# ── Demo script (fallback) ────────────────────────────────────────────

DEMO_SCRIPT = {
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
