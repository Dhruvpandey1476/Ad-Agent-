"""
main.py – CrowdWisdomTrading Daily Ads AI Agent
================================================
Orchestrates the four-agent CrewAI pipeline:

  Agent 1  →  Scrape Meta Ads Library via Apify
  Agent 2  →  Extract marketing / pain / concepts from winning ads
  Agent 3  →  Fetch GDrive data + write 60-second ad script
  Agent 4  →  Generate ElevenLabs voiceover + Remotion video project

Run:
    python main.py
    python main.py --skip-scrape   # Skip Agent 1 (use existing raw_ads.json)
    python main.py --agents 2,3,4  # Run only specified agents
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from crewai import Crew, Process
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from config import settings
from agents import (
    agent1_ad_scraper,
    agent2_marketing_extractor,
    agent3_script_writer,
    agent4_video_creator,
)
from utils import get_logger

console = Console()
logger = get_logger("main")


# ── CLI ───────────────────────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="CrowdWisdomTrading Ad AI Agent Pipeline"
    )
    p.add_argument(
        "--skip-scrape",
        action="store_true",
        help="Skip Agent 1 and use existing outputs/ads_json/raw_ads.json",
    )
    p.add_argument(
        "--agents",
        type=str,
        default="1,2,3,4",
        help="Comma-separated list of agents to run (e.g. '2,3,4')",
    )
    return p.parse_args()


# ── Pipeline ──────────────────────────────────────────────────────────

def run_pipeline(run_agents: list[int]) -> dict:
    settings.validate()
    settings.ensure_output_dirs()

    console.print(
        Panel.fit(
            "[bold cyan]CrowdWisdomTrading – Daily Ads AI Agent[/]\n"
            f"Agents to run: {run_agents}\n"
            f"Output dir:    {settings.OUTPUT_DIR}",
            title="[bold]>> Starting pipeline",
        )
    )

    results: dict[int, str] = {}
    start_time = time.time()

    # ── Agent 1: Scrape ────────────────────────────────────────────
    if 1 in run_agents:
        logger.info("[bold]▶ Agent 1: Meta Ads Scraper[/]")
        a1 = agent1_ad_scraper.build_agent()
        t1 = agent1_ad_scraper.build_task(a1)
        crew1 = Crew(
            agents=[a1],
            tasks=[t1],
            process=Process.sequential,
            verbose=True,
        )
        result1 = crew1.kickoff()
        results[1] = str(result1)
        logger.info("[green]✓ Agent 1 complete[/]")
    else:
        logger.info("[yellow]Skipping Agent 1 (--skip-scrape)[/]")
        results[1] = "Skipped"

    # ── Agent 2: Marketing Extractor ───────────────────────────────
    if 2 in run_agents:
        logger.info("[bold]▶ Agent 2: Marketing Intelligence Extractor[/]")
        a2 = agent2_marketing_extractor.build_agent()
        t2 = agent2_marketing_extractor.build_task(a2, results.get(1, ""))
        crew2 = Crew(
            agents=[a2],
            tasks=[t2],
            process=Process.sequential,
            verbose=True,
        )
        result2 = crew2.kickoff()
        results[2] = str(result2)
        logger.info("[green]✓ Agent 2 complete[/]")

    # ── Agent 3: Script Writer ─────────────────────────────────────
    if 3 in run_agents:
        logger.info("[bold]▶ Agent 3: Ad Script Writer[/]")
        a3 = agent3_script_writer.build_agent()
        t3 = agent3_script_writer.build_task(a3, results.get(2, ""))
        crew3 = Crew(
            agents=[a3],
            tasks=[t3],
            process=Process.sequential,
            verbose=True,
        )
        result3 = crew3.kickoff()
        results[3] = str(result3)
        logger.info("[green]✓ Agent 3 complete[/]")

    # ── Agent 4: Video Creator ─────────────────────────────────────
    if 4 in run_agents:
        logger.info("[bold]▶ Agent 4: Video Production Director[/]")
        a4 = agent4_video_creator.build_agent()
        t4 = agent4_video_creator.build_task(a4, results.get(3, ""))
        crew4 = Crew(
            agents=[a4],
            tasks=[t4],
            process=Process.sequential,
            verbose=True,
        )
        result4 = crew4.kickoff()
        results[4] = str(result4)
        logger.info("[green]✓ Agent 4 complete[/]")

    elapsed = time.time() - start_time
    return {"results": results, "elapsed_seconds": round(elapsed, 1)}


# ── Summary ───────────────────────────────────────────────────────────

def print_summary(pipeline_result: dict) -> None:
    elapsed = pipeline_result["elapsed_seconds"]
    results = pipeline_result["results"]

    table = Table(title="Pipeline Summary", show_lines=True)
    table.add_column("Agent", style="cyan", justify="center")
    table.add_column("Description", style="white")
    table.add_column("Output Files", style="green")

    rows = [
        (
            "1 – Ad Scraper",
            "Meta Ads Library scrape via Apify",
            "outputs/ads_json/raw_ads.json",
        ),
        (
            "2 – Marketing Extractor",
            "Pain points, hooks, concepts",
            "outputs/ads_json/marketing_insights.json",
        ),
        (
            "3 – Script Writer",
            "60-second ad script from GDrive data",
            "outputs/scripts/ad_script.json\noutputs/scripts/ad_script.txt",
        ),
        (
            "4 – Video Creator",
            "ElevenLabs voiceover + Remotion project",
            "outputs/videos/voiceover.mp3\noutputs/videos/remotion_project/",
        ),
    ]

    for agent_name, desc, files in rows:
        status = "[OK]" if any(str(k) in agent_name for k in results) else "[SKIP]"
        table.add_row(f"{status} {agent_name}", desc, files)

    console.print(table)
    console.print(
        Panel.fit(
            f"[bold green]Pipeline complete in {elapsed}s[/]\n\n"
            "[bold]Next step – render the video:[/]\n"
            f"  cd {settings.VIDEOS_DIR / 'remotion_project'}\n"
            "  npm install\n"
            "  npm run build\n"
            "  → out/ad.mp4",
            title="[bold]✓ Done",
        )
    )


# ── Entry point ───────────────────────────────────────────────────────

def main() -> None:
    args = parse_args()

    # Parse agent list
    try:
        run_agents = [int(x.strip()) for x in args.agents.split(",")]
    except ValueError:
        console.print("[red]--agents must be comma-separated integers, e.g. '1,2,3,4'[/]")
        sys.exit(1)

    if args.skip_scrape and 1 in run_agents:
        run_agents.remove(1)

    try:
        result = run_pipeline(run_agents)
        print_summary(result)
    except ValueError as exc:
        # Missing API keys
        console.print(f"[bold red]Configuration error:[/] {exc}")
        sys.exit(1)
    except KeyboardInterrupt:
        console.print("\n[yellow]Pipeline interrupted by user.[/]")
        sys.exit(0)
    except Exception as exc:
        logger.exception(f"Unexpected error: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
