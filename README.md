# CrowdWisdomTrading – Daily Ads AI Agent

> **Intern Assessment Submission** by Dhruv  
> Built with CrewAI · OpenRouter (LLaMA 3.1 8B free) · Apify · ElevenLabs · Remotion

---

## Overview

A fully-automated four-agent pipeline that:

1. **Scrapes** the Meta Ads Library for winning trading-niche ads (last 30 days) via Apify  
2. **Extracts** marketing intelligence — pain points, hooks, persuasion frameworks  
3. **Writes** a 60-second video ad script using your Google Drive product data  
4. **Produces** a complete Remotion video project with ElevenLabs voiceover + animated subtitles

```
Meta Ads Library  →  Marketing Insights  →  Ad Script  →  Video (MP4)
    [Agent 1]            [Agent 2]           [Agent 3]     [Agent 4]
```

---

## Architecture

```
crowdwisdom_ad_agent/
├── main.py                        # Entry point / pipeline orchestrator
├── requirements.txt
├── .env.example                   # Copy → .env and fill keys
│
├── config/
│   └── settings.py                # Central typed config (loads .env)
│
├── agents/
│   ├── agent1_ad_scraper.py       # Meta Ads scraper via Apify
│   ├── agent2_marketing_extractor.py  # Pain point / hook extractor
│   ├── agent3_script_writer.py    # GDrive fetch + 60s script writer
│   └── agent4_video_creator.py    # ElevenLabs TTS + Remotion builder
│
├── tools/
│   ├── apify_scraper.py           # Apify Meta Ads Library tool
│   ├── gdrive_fetcher.py          # Google Drive document fetcher
│   ├── elevenlabs_tts.py          # ElevenLabs Text-to-Speech tool
│   └── remotion_builder.py        # Remotion React video generator
│
├── utils/
│   ├── logger.py                  # Rich-based structured logger
│   └── helpers.py                 # retry(), save_json(), date helpers
│
└── outputs/
    ├── ads_json/
    │   ├── raw_ads.json           # Agent 1: ranked ads from Meta
    │   └── marketing_insights.json # Agent 2: extracted concepts
    ├── scripts/
    │   ├── ad_script.json         # Agent 3: structured script
    │   └── ad_script.txt          # Human-readable script
    └── videos/
        ├── voiceover.mp3          # Agent 4: ElevenLabs audio
        └── remotion_project/      # Agent 4: full Remotion project
            ├── package.json
            ├── tsconfig.json
            ├── scenes.json
            └── src/
                ├── Root.tsx
                ├── Composition.tsx
                ├── Scene.tsx
                └── Subtitle.tsx
```

---

## Quick Start

### 1. Clone & install

```bash
git clone https://github.com/YOUR_USERNAME/crowdwisdom-ad-agent.git
cd crowdwisdom-ad-agent
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env`:

| Variable | Required | Where to get it |
|---|---|---|
| `OPENROUTER_API_KEY` | ✅ | [openrouter.ai/keys](https://openrouter.ai/keys) – free |
| `APIFY_API_TOKEN` | ✅ | [console.apify.com/account/integrations](https://console.apify.com/account/integrations) – free tier |
| `ELEVENLABS_API_KEY` | ⚠️ optional | [elevenlabs.io](https://elevenlabs.io) – free tier (10k chars/mo) |
| `GDRIVE_FILE_ID` | ⚠️ optional | Google Drive file ID from the URL |
| `GDRIVE_CREDENTIALS_PATH` | ⚠️ optional | Path to service account JSON |

> **Without ElevenLabs**: the agent generates a placeholder manifest and the Remotion project still builds – just add the audio file manually later.  
> **Without GDrive**: the agent uses a built-in CrowdWisdomTrading product profile.

### 3. Run the full pipeline

```bash
python main.py
```

### 4. Run specific agents

```bash
# Skip scraping (reuse existing raw_ads.json)
python main.py --skip-scrape

# Run only agents 2, 3, 4
python main.py --agents 2,3,4

# Run only agent 3 (re-write script)
python main.py --agents 3
```

### 5. Render the video

After the pipeline completes:

```bash
cd outputs/videos/remotion_project
npm install
npm start          # Preview in browser (http://localhost:3000)
npm run build      # Render to out/ad.mp4
```

---

## Agent Details

### Agent 1 – Meta Ads Scraper
- Uses Apify actor `apidojo/meta-ads-library-scraper` (free tier)
- Searches 8 trading-niche keywords
- Filters to ads active in the last 30 days
- Scores ads: +3 video, +2 strong CTA, +1/platform, +recency bonus
- Saves top 30 to `outputs/ads_json/raw_ads.json`

### Agent 2 – Marketing Intelligence Extractor
- Reads scraped ads
- Extracts 5+ pain points, 5+ emotional triggers, 5+ hooks
- Identifies persuasion frameworks (PAS, AIDA, Before/After)
- Produces top 3 ad concepts
- Saves to `outputs/ads_json/marketing_insights.json`

### Agent 3 – Script Writer
- Fetches company profile from Google Drive (or uses built-in fallback)
- Loads Agent 2 insights
- Writes a 60-second direct response script (~150 words)
- 6-scene structure: Hook → Agitate → Solution → Proof → Desire → CTA
- Saves to `outputs/scripts/ad_script.json` + `.txt`

### Agent 4 – Video Creator
- Generates ElevenLabs MP3 voiceover from script
- Builds complete Remotion React project:
  - 1080×1920 (Stories/Reels format), 30fps, 60s
  - Scene-by-scene sequences with spring animations
  - Auto-chunked animated subtitles with brand color accent
  - Audio sync via Remotion's `<Audio>` component
  - Brand-colored CTA button on final scene

---

## LLM Configuration

Using OpenRouter with `meta-llama/llama-3.1-8b-instruct:free` (100% free).

To use a different model, change `OPENROUTER_MODEL` in `.env`:

```
# Other free models on OpenRouter:
OPENROUTER_MODEL=google/gemma-2-9b-it:free
OPENROUTER_MODEL=mistralai/mistral-7b-instruct:free
OPENROUTER_MODEL=microsoft/phi-3-mini-128k-instruct:free
```

---

## Apify Token

The Apify free tier includes:
- **$5 free credits** on signup (no credit card needed)
- The Meta Ads Library scraper typically costs ~$0.10–0.30 per run
- Add your token to `.env` as `APIFY_API_TOKEN`

---

## Error Handling & Logging

- All API calls wrapped in `@retry(max_attempts=3, backoff=2.0)`
- Rich-formatted logs with timestamps at every step
- Graceful degradation: if Apify fails for a keyword, it skips and continues
- If GDrive is unconfigured, falls back to built-in product profile
- If ElevenLabs is unconfigured, saves a manifest for manual audio addition
- Each agent saves its output to disk before passing to the next

---

## Scaling Opportunities

- **Parallel keyword scraping**: run Apify actors concurrently with `asyncio`
- **A/B variants**: Agent 3 can generate 3 script variants; Agent 4 renders all three
- **Scheduled daily runs**: wrap in a cron job / GitHub Actions workflow
- **Multi-language**: add a translation agent between 3 and 4
- **Analytics feedback loop**: feed ad performance data back to Agent 2 for continuous improvement

---

## Tech Stack

| Layer | Technology |
|---|---|
| Agent framework | [CrewAI](https://docs.crewai.com/) |
| LLM | OpenRouter + LLaMA 3.1 8B (free) |
| Ad research | [Apify](https://apify.com) – Meta Ads Library scraper |
| Company data | Google Drive API |
| Voice | [ElevenLabs](https://elevenlabs.io) TTS |
| Video | [Remotion](https://www.remotion.dev) (React-based programmatic video) |
| Logging | [Rich](https://rich.readthedocs.io/) |

---

## Submission Checklist

- [x] Working CrewAI pipeline with 4 agents
- [x] Apify integration for Meta Ads scraping
- [x] Marketing intelligence extraction
- [x] Google Drive data fetching
- [x] ElevenLabs voiceover generation
- [x] Remotion video project with subtitles
- [x] JSON output at every stage
- [x] Retry/error handling throughout
- [x] Rich logging
- [x] CLI flags for flexibility
- [x] Clear documentation

---

*Built by Dhruv | Tranquiex Technologies AI/ML Intern*
