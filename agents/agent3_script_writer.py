"""
agents/agent3_script_writer.py

Agent 3 – Ad Script Writer
Fetches company data from Google Drive and writes a 60-second ad script
based on the marketing insights from Agent 2.
"""
from __future__ import annotations

import json
from pathlib import Path

from crewai import Agent, Task
from crewai.llm import LLM
from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from config import settings
from tools import GDriveFetcherTool
from utils import get_logger, load_json, save_json

logger = get_logger("agent3")


# ── Inline tool: load marketing insights ─────────────────────────────

class LoadInsightsInput(BaseModel):
    file_path: str = Field(
        default_factory=lambda: str(settings.ADS_JSON_DIR / "marketing_insights.json")
    )


class LoadInsightsTool(BaseTool):
    name: str = "load_marketing_insights"
    description: str = "Loads the marketing insights JSON produced by Agent 2."
    args_schema: type[BaseModel] = LoadInsightsInput

    def _run(self, file_path: str | None = None) -> str:
        path = Path(file_path or str(settings.ADS_JSON_DIR / "marketing_insights.json"))
        try:
            return json.dumps(load_json(path), indent=2)
        except FileNotFoundError:
            logger.warning("Marketing insights file not found – using empty context.")
            return json.dumps({})


class SaveScriptInput(BaseModel):
    script: str = Field(description="The complete 60-second ad script")
    headline: str = Field(description="Main ad headline (5-8 words)")
    cta: str = Field(description="Call-to-action text (3-6 words)")


class SaveScriptTool(BaseTool):
    name: str = "save_ad_script"
    description: str = "Saves the final ad script and metadata to disk."
    args_schema: type[BaseModel] = SaveScriptInput

    def _run(self, script: str, headline: str, cta: str) -> str:
        data = {
            "headline": headline,
            "cta": cta,
            "script": script,
            "word_count": len(script.split()),
            "estimated_duration_seconds": round(len(script.split()) / 2.5),  # ~150wpm
        }
        path = save_json(data, settings.SCRIPTS_DIR / "ad_script.json")
        # Also save as plain text
        txt_path = settings.SCRIPTS_DIR / "ad_script.txt"
        txt_path.write_text(
            f"HEADLINE: {headline}\nCTA: {cta}\n\n{script}", encoding="utf-8"
        )
        logger.info(f"Script saved → {path}")
        return json.dumps({"status": "saved", "json_path": str(path), "txt_path": str(txt_path)})


# ── Agent & Task ──────────────────────────────────────────────────────

def build_agent() -> Agent:
    llm = LLM(
        model="openrouter/meta-llama/llama-3.1-8b-instruct",
        api_key=settings.OPENROUTER_API_KEY,
        api_base=settings.OPENROUTER_BASE_URL,
    )
    
    return Agent(
        role="Direct Response Ad Copywriter",
        goal=(
            "Write a compelling 60-second video ad script for CrowdWisdomTrading "
            "that connects deeply with the target audience's pain points, uses a "
            "strong opening hook, builds desire, and ends with a clear CTA."
        ),
        backstory=(
            "You are a world-class direct response copywriter who has written ads "
            "generating millions in revenue for financial services companies. You "
            "understand the strict FTC/Meta advertising rules for financial products "
            "and always write compliant, truthful copy. You write in a conversational, "
            "authentic voice that resonates with everyday retail investors."
        ),
        tools=[
            LoadInsightsTool(),
            GDriveFetcherTool(),
            SaveScriptTool(),
        ],
        llm=llm,
        verbose=True,
        allow_delegation=False,
        max_iter=4,
    )


def build_task(agent: Agent, agent2_output: str = "") -> Task:
    script_guide = """
AD SCRIPT FORMAT (60 seconds = ~150 words at speaking pace):

[SCENE 1] HOOK (0-5s)
Open with a bold, provocative statement or relatable pain point.
(Visual direction in parentheses)

[SCENE 2] AGITATION (5-15s)
Make the problem feel real and urgent.
(Visual direction)

[SCENE 3] SOLUTION INTRO (15-25s)
Introduce CrowdWisdomTrading as the answer.
(Visual direction)

[SCENE 4] PROOF/CREDIBILITY (25-40s)
Back it up with a specific claim, number, or social proof.
(Visual direction)

[SCENE 5] DESIRE (40-52s)
Paint the picture of what life looks like with the product.
(Visual direction)

[SCENE 6] CTA (52-60s)
Clear, urgent call to action.
(Visual direction)
"""

    return Task(
        description=(
            "Create a 60-second video ad script for CrowdWisdomTrading.\n\n"
            "Steps:\n"
            "1. Load marketing insights via load_marketing_insights tool\n"
            "2. Fetch company/product data via gdrive_fetcher tool\n"
            "3. Write a script following this structure:\n"
            f"{script_guide}\n"
            "4. The script must:\n"
            "   - Open with a hook addressing a top pain point from the insights\n"
            "   - Use specific numbers/stats from the company profile\n"
            "   - Include scene-by-scene visual direction in (parentheses)\n"
            "   - End with a clear, action-oriented CTA\n"
            "   - Be approximately 140-160 words (60s at 2.5 words/second)\n"
            "5. Also produce: a 5-8 word headline and a 3-6 word CTA button text\n"
            "6. Save everything via the save_ad_script tool\n\n"
            f"Context from Agent 2: {agent2_output[:300] if agent2_output else 'See marketing_insights.json'}"
        ),
        expected_output=(
            "A complete 60-second ad script in [SCENE X] format with visual directions, "
            "plus headline and CTA text. Confirm the script was saved to disk with word count."
        ),
        agent=agent,
        output_file=str(settings.SCRIPTS_DIR / "agent3_report.txt"),
    )
