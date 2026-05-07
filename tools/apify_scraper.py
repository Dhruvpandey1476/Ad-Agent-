"""
tools/apify_scraper.py

CrewAI-compatible tool that scrapes the Meta Ads Library via the
Apify actor `apidojo/meta-ads-library-scraper` (free tier) and returns
the top performing ads from the last N days for the trading niche.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Optional, Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from apify_client import ApifyClient

from config import settings
from utils import get_logger, retry, save_json, days_ago, iso_date

logger = get_logger("apify_scraper")


# ── Input schema ──────────────────────────────────────────────────────

class ApifyScraperInput(BaseModel):
    keywords: list[str] = Field(
        default_factory=lambda: settings.NICHE_KEYWORDS,
        description="Search keywords for the Meta Ads Library",
    )
    lookback_days: int = Field(
        default=settings.AD_LOOKBACK_DAYS,
        description="Only keep ads active in the last N days",
    )
    max_ads: int = Field(default=50, description="Maximum ads to retrieve per keyword")


# ── Tool ──────────────────────────────────────────────────────────────

class MetaAdScraperTool(BaseTool):
    name: str = "meta_ads_scraper"
    description: str = (
        "Scrapes the Meta (Facebook/Instagram) Ads Library for trading-niche ads "
        "active in the last 30 days. Returns structured JSON with ad details, "
        "performance signals, and creative content."
    )
    args_schema: Type[BaseModel] = ApifyScraperInput

    # ── Public run ─────────────────────────────────────────────────

    def _run(
        self,
        keywords: list[str] | None = None,
        lookback_days: int = 30,
        max_ads: int = 50,
    ) -> str:
        keywords = keywords or settings.NICHE_KEYWORDS
        logger.info(f"[cyan]MetaAdScraperTool[/] starting – {len(keywords)} keyword(s), "
                    f"lookback={lookback_days}d, max={max_ads}")

        client = ApifyClient(settings.APIFY_API_TOKEN)
        cutoff = days_ago(lookback_days)
        all_ads: list[dict] = []

        for kw in keywords:
            try:
                ads = self._scrape_keyword(client, kw, max_ads)
                filtered = self._filter_recent(ads, cutoff)
                logger.info(f"  Keyword '{kw}': {len(ads)} raw → {len(filtered)} after date filter")
                all_ads.extend(filtered)
            except Exception as exc:
                logger.warning(f"  [yellow]Skipping keyword '{kw}': {exc}[/]")

        # Deduplicate by ad_id
        seen: set[str] = set()
        unique_ads: list[dict] = []
        for ad in all_ads:
            aid = ad.get("id") or ad.get("adArchiveID") or ad.get("ad_archive_id", "")
            if aid and aid not in seen:
                seen.add(str(aid))
                unique_ads.append(ad)

        # Score and rank ads
        ranked = self._rank_ads(unique_ads)
        top_ads = ranked[:30]  # Keep top 30

        output_path = settings.ADS_JSON_DIR / "raw_ads.json"
        save_json(top_ads, output_path)

        summary = {
            "total_scraped": len(all_ads),
            "unique_ads": len(unique_ads),
            "top_ads_saved": len(top_ads),
            "output_file": str(output_path),
            "ads": top_ads,
        }

        logger.info(f"[green]✓ Scraping complete.[/] Top {len(top_ads)} ads saved to {output_path}")
        return json.dumps(summary, indent=2, default=str)

    # ── Private helpers ────────────────────────────────────────────

    @retry(max_attempts=3, delay_seconds=3.0)
    def _scrape_keyword(
        self, client: ApifyClient, keyword: str, max_results: int
    ) -> list[dict]:
        """Run Apify actor for a single keyword and return raw items."""
        run_input = {
            "searchTerms": [keyword],
            "adType": "ALL",
            "country": "US",
            "maxResults": max_results,
            "publisherPlatforms": ["facebook", "instagram"],
        }

        logger.info(f"  Apify run: '{keyword}' …")
        run = client.actor("apidojo/meta-ads-library-scraper").call(run_input=run_input)
        items = list(
            client.dataset(run["defaultDatasetId"]).iterate_items()
        )
        return items

    @staticmethod
    def _filter_recent(ads: list[dict], cutoff: datetime) -> list[dict]:
        """Keep only ads whose start_date is >= cutoff."""
        result = []
        for ad in ads:
            # Meta Ads Library returns dates in multiple possible fields
            date_str = (
                ad.get("startDate")
                or ad.get("start_date")
                or ad.get("ad_delivery_start_time")
                or ""
            )
            if not date_str:
                # No date info – include with low score
                result.append(ad)
                continue
            try:
                # Handle both ISO strings and UNIX timestamps
                if isinstance(date_str, (int, float)):
                    dt = datetime.fromtimestamp(date_str, tz=timezone.utc)
                else:
                    dt = datetime.fromisoformat(str(date_str).replace("Z", "+00:00"))
                if dt >= cutoff:
                    result.append(ad)
            except Exception:
                result.append(ad)  # Unparseable date – include anyway
        return result

    @staticmethod
    def _rank_ads(ads: list[dict]) -> list[dict]:
        """
        Score each ad with a simple heuristic:
          +3 if has video creative
          +2 if has a strong CTA (buy/sign up/learn more)
          +2 if running across multiple platforms
          +1 per platform beyond the first
          + recency bonus (newer = better)
        """
        strong_ctas = {"buy", "sign up", "learn more", "get started", "join", "try"}

        def score(ad: dict) -> float:
            s = 0.0
            # Video
            creative = ad.get("snapshot", {}) or {}
            if creative.get("videos") or ad.get("videoUrl"):
                s += 3
            # CTA
            cta_text = str(ad.get("ctaText") or ad.get("cta_text") or "").lower()
            if any(c in cta_text for c in strong_ctas):
                s += 2
            # Platforms
            platforms = ad.get("publisherPlatforms") or ad.get("publisher_platforms") or []
            if isinstance(platforms, list):
                s += max(0, len(platforms) - 1)
            # Recency (days since start, lower = newer = higher bonus)
            date_str = ad.get("startDate") or ad.get("start_date") or ""
            try:
                if date_str:
                    dt = datetime.fromisoformat(str(date_str).replace("Z", "+00:00"))
                    age_days = (datetime.now(tz=timezone.utc) - dt).days
                    s += max(0, 30 - age_days) / 10  # max +3
            except Exception:
                pass
            ad["_score"] = round(s, 2)
            return s

        return sorted(ads, key=score, reverse=True)
