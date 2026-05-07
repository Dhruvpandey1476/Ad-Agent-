"""
agents/agent4_video_creator.py

Agent 4 – Video Production Orchestrator
Loads the ad script, generates the ElevenLabs voiceover, and builds
the complete Remotion video project with subtitles.
"""
from __future__ import annotations

import json
from pathlib import Path

from crewai import Agent, Task
from crewai.tools import BaseTool
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

from config import settings
from tools import ElevenLabsTTSTool, RemotionBuilderTool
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
    llm = ChatOpenAI(
        model=settings.OPENROUTER_MODEL,
        api_key=settings.OPENROUTER_API_KEY,
        base_url=settings.OPENROUTER_BASE_URL,
    )
    
    return Agent(
        role="Video Production Director",
        goal=(
            "Produce a professional 60-second video ad for CrowdWisdomTrading by: "
            "(1) generating a voiceover with ElevenLabs, "
            "(2) building a Remotion video project with animated subtitles and scene transitions."
        ),
        backstory=(
            "You are a creative director with expertise in short-form video advertising. "
            "You bridge the gap between copywriting and video production, knowing exactly "
            "how to translate a script into a visually compelling ad. You are familiar with "
            "programmatic video generation using React/Remotion."
        ),
        tools=[
            LoadScriptTool(),
            ElevenLabsTTSTool(),
            RemotionBuilderTool(),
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
            "Steps in order:\n"
            "1. Load the ad script using load_ad_script tool\n"
            "   - Extract: script text, headline, and CTA\n\n"
            "2. Generate voiceover using elevenlabs_tts tool:\n"
            "   - Pass the full script text\n"
            "   - Save as 'voiceover.mp3'\n"
            "   - Note the audio_path from the result\n\n"
            "3. Build the Remotion video project using remotion_builder tool:\n"
            "   - Pass the script_text, audio_path from step 2, headline, and CTA\n"
            "   - Use brand_color '#00D4AA' (CrowdWisdomTrading teal)\n\n"
            "4. Report back:\n"
            "   - Confirm all files were created\n"
            "   - Provide the exact render command to generate the final MP4\n"
            "   - List what was created and where\n\n"
            f"Context from Agent 3: {agent3_output[:200] if agent3_output else 'See ad_script.json'}"
        ),
        expected_output=(
            "Confirmation that the voiceover MP3 was generated (or placeholder created) and "
            "the Remotion project was fully built. Include the exact npm/npx command to render "
            "the final MP4, the project directory path, and a list of all files created."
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
