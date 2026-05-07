"""
agents/agent2_marketing_extractor.py

Agent 2 – Marketing Intelligence Extractor
Analyses the scraped ads and extracts:
  • Core pain points being targeted
  • Emotional triggers and hooks
  • Persuasion frameworks (AIDA, PAS, etc.)
  • Visual and copy patterns that work
"""
from __future__ import annotations

import json
from pathlib import Path

from crewai import Agent, Task
from crewai.tools import BaseTool
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

from config import settings
from utils import get_logger, load_json, save_json

logger = get_logger("agent2")


# ── Inline tool: load ads from JSON ──────────────────────────────────

class LoadAdsInput(BaseModel):
    file_path: str = Field(
        default_factory=lambda: str(settings.ADS_JSON_DIR / "raw_ads.json")
    )


class LoadAdsFileTool(BaseTool):
    name: str = "load_ads_file"
    description: str = (
        "Loads the scraped ads JSON file produced by Agent 1. "
        "Returns the list of ads as a JSON string for analysis."
    )
    args_schema: type[BaseModel] = LoadAdsInput

    def _run(self, file_path: str | None = None) -> str:
        path = Path(file_path or str(settings.ADS_JSON_DIR / "raw_ads.json"))
        try:
            ads = load_json(path)
            logger.info(f"Loaded {len(ads)} ads from {path}")
            return json.dumps(ads, indent=2, default=str)
        except FileNotFoundError:
            logger.warning(f"Ads file not found at {path}. Using demo data.")
            return json.dumps(DEMO_ADS, indent=2)


class SaveMarketingInsightsInput(BaseModel):
    insights: str = Field(description="JSON string of extracted marketing insights")


class SaveMarketingInsightsTool(BaseTool):
    name: str = "save_marketing_insights"
    description: str = "Saves the extracted marketing insights to a JSON file."
    args_schema: type[BaseModel] = SaveMarketingInsightsInput

    def _run(self, insights: str) -> str:
        try:
            data = json.loads(insights)
        except json.JSONDecodeError:
            data = {"raw_insights": insights}
        path = save_json(data, settings.ADS_JSON_DIR / "marketing_insights.json")
        return f"Insights saved to {path}"


# ── Agent & Task ──────────────────────────────────────────────────────

def build_agent() -> Agent:
    llm = ChatOpenAI(
        model=settings.OPENROUTER_MODEL,
        api_key=settings.OPENROUTER_API_KEY,
        base_url=settings.OPENROUTER_BASE_URL,
    )
    
    return Agent(
        role="Marketing Intelligence Analyst",
        goal=(
            "Extract actionable marketing intelligence from winning Meta ads. "
            "Identify the pain points, emotional triggers, persuasion frameworks, "
            "hooks, and copywriting patterns that make these ads effective."
        ),
        backstory=(
            "You are a conversion copywriter and marketing psychologist with 10+ years "
            "of experience analysing what makes paid ads convert. You understand the "
            "psychology of financial anxiety and aspiration that drives trading-niche "
            "buyers. You are expert at identifying patterns across ad creatives."
        ),
        tools=[LoadAdsFileTool(), SaveMarketingInsightsTool()],
        llm=llm,
        verbose=True,
        allow_delegation=False,
        max_iter=3,
    )


def build_task(agent: Agent, agent1_output: str = "") -> Task:
    return Task(
        description=(
            "Analyse the top-performing Meta ads from the trading niche (loaded via "
            "the load_ads_file tool) and extract a comprehensive marketing intelligence "
            "report.\n\n"
            "You must identify and structure:\n"
            "1. **Pain Points** (≥5): The fears, frustrations, and failures the ads address\n"
            "2. **Emotional Triggers** (≥5): Emotions activated (FOMO, greed, fear, hope…)\n"
            "3. **Hooks** (≥5): Opening lines/visuals that grab attention in the first 3 seconds\n"
            "4. **Persuasion Frameworks**: PAS, AIDA, Before/After, Social proof patterns\n"
            "5. **CTA Patterns**: What calls-to-action appear most frequently\n"
            "6. **Visual Patterns**: Common visual styles, text overlays, colour schemes\n"
            "7. **Top 3 Ad Concepts**: Brief descriptions of the best-performing ad ideas\n\n"
            "Save the structured insights as JSON via the save_marketing_insights tool.\n"
            f"Context from Agent 1: {agent1_output[:500] if agent1_output else 'See raw_ads.json'}"
        ),
        expected_output=(
            "A structured marketing intelligence report in JSON format covering pain points, "
            "emotional triggers, hooks, persuasion frameworks, CTA patterns, visual patterns, "
            "and the top 3 ad concepts. Confirm the file was saved successfully."
        ),
        agent=agent,
        output_file=str(settings.ADS_JSON_DIR / "agent2_report.txt"),
    )


# ── Demo data (used when Apify file is absent) ────────────────────────

DEMO_ADS = [
    {
        "id": "demo_1",
        "body": "Tired of watching the market while you work? Get real-time alerts sent straight to your phone. Over 50,000 traders trust our signals. Join free today.",
        "ctaText": "Sign Up",
        "publisherPlatforms": ["facebook", "instagram"],
        "_score": 6.5,
    },
    {
        "id": "demo_2",
        "body": "I lost $15,000 following Reddit tips. Then I found CrowdWisdom and recovered it in 3 months. Here's how.",
        "ctaText": "Learn More",
        "publisherPlatforms": ["facebook"],
        "_score": 5.8,
    },
    {
        "id": "demo_3",
        "body": "The stock market isn't rigged against you. You just need the right signals. 23% average ROI in 2024. Start your free trial.",
        "ctaText": "Get Started",
        "publisherPlatforms": ["facebook", "instagram", "messenger"],
        "_score": 7.2,
    },
]
