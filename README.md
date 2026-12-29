# 🎓 Scholarship Scout

A multi-agent system that takes a student profile and finds matching scholarships and internships from the web. Three AI agents — Searcher, Extractor, and Ranker — work together to discover, parse, and score opportunities, producing a ranked Markdown report.

## Architecture

```
profile.yaml → Orchestrator
                  ├── Searcher Agent (Gemini AI → SerpAPI)
                  ├── Extractor Agent (httpx + BeautifulSoup → Gemini AI)
                  └── Ranker Agent (Gemini AI scoring)
                        ↓
                  report.md (ranked opportunities)
```

### How it works

1. **Searcher** — Takes the student profile and uses Gemini to generate targeted search queries, then runs them through SerpAPI to collect URLs
2. **Extractor** — Fetches each page, strips HTML to text, and uses Gemini to extract structured opportunity data (name, type, eligibility, deadline, award amount)
3. **Ranker** — Scores each opportunity 0–100% based on how well it matches the student's major, GPA, year, university, and interests
4. **Orchestrator** — Coordinates all three agents, deduplicates results, and generates the final Markdown report

### Features

- Parallelized agents (ThreadPoolExecutor) for fast execution
- SQLite caching layer with TTL to avoid re-fetching pages
- YAML-based student profiles
- Ranked Markdown report with summary table + detailed breakdowns
- Configurable search depth via environment variables

## Tech Stack

- **Python 3.10+**
- **Gemini AI** (google-genai SDK) — query generation, data extraction, scoring
- **SerpAPI** — web search
- **httpx + BeautifulSoup** — HTML fetching and parsing
- **Pydantic** — data validation
- **Click** — CLI interface
- **SQLite** — caching

## Setup

```bash
# Clone the repo
git clone https://github.com/CeeJay1241/scholarship-scout.git
cd scholarship-scout

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -e ".[dev]"

# Configure API keys
cp .env.example .env
# Edit .env with your GEMINI_API_KEY and SERPAPI_API_KEY
```

## Usage

```bash
# Run with the example profile
python3 -m scout.cli examples/profile.yaml

# Run with a custom output path
python3 -m scout.cli my_profile.yaml -o results.md
```

## Example Profile

```yaml
name: CeeJay Alim
major: Computer Science
gpa: 3.9
year: sophomore
university: Howard University
interests:
  - AI/ML
  - software engineering
  - cybersecurity
```

## Sample Output

See [`examples/sample_report.md`](examples/sample_report.md) for a full report.

Top results from a sample run:

| # | Name | Type | Score |
|---|------|------|-------|
| 1 | Software Engineer Program Internship (JPMorgan) | internship | 98% |
| 2 | AI-CARE Summer REU (Johns Hopkins) | internship | 98% |
| 3 | HBCU Scholarships — AI, STEM & Founder Awards | scholarship | 95% |
| 4 | Dan Herbatschek Scholarship | scholarship | 95% |
| 5 | Kempner Institute AI/ML Internship (Harvard) | internship | 95% |

## Configuration

Set these in your `.env` file:

| Variable | Default | Description |
|----------|---------|-------------|
| `GEMINI_API_KEY` | — | Google AI Studio API key (required) |
| `SERPAPI_API_KEY` | — | SerpAPI key (required) |
| `GEMINI_MODEL` | `gemini-2.0-flash` | Gemini model to use |
| `NUM_SEARCH_QUERIES` | `5` | Number of search queries to generate |
| `MAX_SEARCH_RESULTS` | `10` | Max results per query |

## API Keys & Billing

### Gemini API
1. Go to [Google AI Studio](https://aistudio.google.com/) and create an API key
2. The **free tier** has strict rate limits (20 requests/day, 5 requests/minute) — the scout will hit these limits and most opportunities will get 0% scores
3. For a full run, you need **paid billing**: go to AI Studio → Settings → Billing and purchase prepay credits ($5 minimum). With the Flash model, a full run costs roughly $0.01–0.02
4. Set `GEMINI_MODEL` in your `.env` to a Flash model available on your account — run this to see your options:
   ```bash
   python3 -c "
   from google import genai
   import os
   from dotenv import load_dotenv
   from pathlib import Path
   load_dotenv(Path('.') / '.env')
   client = genai.Client(api_key=os.getenv('GEMINI_API_KEY'))
   for m in client.models.list():
       if 'generateContent' in (m.supported_actions or []):
           print(m.name)
   "
   ```

### SerpAPI
1. Sign up at [serpapi.com](https://serpapi.com/) — the free tier gives 100 searches/month, which is plenty for testing
2. Copy your API key from the dashboard

## Running Tests

```bash
pytest
```

## Demo

[![asciicast](https://asciinema.org/a/1277383.svg)](https://asciinema.org/a/1277383)

**Timestamps:**
- `0:11` — Student profile input
- `0:34` — Pipeline start
- `0:36` — Phase 1: Search (Gemini query generation + SerpAPI)
- `1:03` — Phase 2: Extract (HTML fetching + Gemini structured extraction)
- `2:47` — Phase 3: Rank (Gemini scoring against student profile)
- `3:04` — Report generated
- `3:15` — Final report rendered with glow