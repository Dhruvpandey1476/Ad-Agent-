"""
agents/agent1_ad_scraper.py

Agent 1 – Ad Discovery
Searches the Meta Ads Library via Apify for ads in the trading niche
and returns the top performing ads from the last 30 days.
"""
from __future__ import annotations

from crewai import Agent, Task
from crewai.llm import LLM

from config import settings
from tools import MetaAdScraperTool
from utils import get_logger

logger = get_logger("agent1")


def build_agent() -> Agent:
    # Use CrewAI's LLM wrapper with litellm provider format for OpenRouter
    llm = LLM(
        model=f"openrouter/{settings.OPENROUTER_MODEL}",
        api_key=settings.OPENROUTER_API_KEY,
        api_base=settings.OPENROUTER_BASE_URL,
    )
    
    return Agent(
        role="Meta Ads Researcher",
        goal=(
            "Find the top-performing Meta (Facebook/Instagram) ads in the trading "
            "and investment signals niche from the last 30 days. Focus on ads that "
            "have strong engagement signals: video creatives, compelling CTAs, and "
            "multi-platform delivery."
        ),
        backstory=(
            "You are an expert digital marketing researcher specialising in paid social "
            "advertising. You know how to identify winning ad creatives by analysing the "
            "Meta Ads Library for patterns in high-performing campaigns. You have deep "
            "knowledge of the trading and fintech niche."
        ),
        tools=[MetaAdScraperTool()],
        llm=llm,
        verbose=True,
        allow_delegation=False,
        max_iter=3,
    )


def build_task(agent: Agent) -> Task:
    return Task(
        description=(
            f"Search the Meta Ads Library for ads related to '{settings.TARGET_DOMAIN}' "
            f"and the trading/investment niche using these keywords: "
            f"{', '.join(settings.NICHE_KEYWORDS)}.\n\n"
            "Requirements:\n"
            f"1. Only include ads active in the last {settings.AD_LOOKBACK_DAYS} days\n"
            "2. Prioritise video ads, multi-platform ads, and ads with strong CTAs\n"
            "3. Rank the ads by performance potential\n"
            "4. Return the top 30 ads as structured JSON saved to outputs/ads_json/raw_ads.json\n"
            "5. Provide a short summary of what ad types and patterns you found"
        ),
        expected_output=(
            "A JSON-formatted summary of the top 30 trading-niche Meta ads from the last "
            "30 days, ranked by performance potential. Include the file path where the "
            "full results were saved. Summarise the dominant ad patterns (hooks used, "
            "visual styles, CTA types)."
        ),
        agent=agent,
        output_file=str(settings.ADS_JSON_DIR / "agent1_report.txt"),
    )
