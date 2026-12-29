"""Extractor agent — fetches a page and uses Gemini to pull structured opportunity data."""

from __future__ import annotations

import json
from datetime import date

import httpx
from bs4 import BeautifulSoup
from google import genai

from scout.config import GEMINI_API_KEY, GEMINI_MODEL
from scout.models import Opportunity, OpportunityType
from scout.searcher import SearchResult


EXTRACTION_PROMPT = """\
You are a data extraction assistant. Given the text content of a web page about a \
scholarship or internship opportunity, extract the following fields:

- name: the name of the scholarship or internship
- opportunity_type: "scholarship" or "internship"
- deadline: application deadline in YYYY-MM-DD format, or null if not found
- eligibility: a JSON array of eligibility requirements as strings
- award_amount: dollar amount or salary range as a string, or null if not found
- description: a 1-2 sentence summary of the opportunity

Return ONLY valid JSON with these exact keys — no markdown, no explanation.
If you cannot determine a field, use null for strings/dates or [] for arrays.

Example output:
{{
  "name": "UNCF Merit Scholarship",
  "opportunity_type": "scholarship",
  "deadline": "2027-03-15",
  "eligibility": ["GPA >= 3.0", "Enrolled at an HBCU", "US Citizen"],
  "award_amount": "$5,000",
  "description": "Merit-based scholarship for HBCU students in STEM fields."
}}

Page content:
{page_text}
"""


class ExtractorAgent:
    """Fetches a URL, strips it to text, and uses Gemini to extract structured data."""

    def __init__(self):
        if not GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY not set — add it to your .env file")
        self.client = genai.Client(api_key=GEMINI_API_KEY)

    def fetch_page_text(self, url: str, max_chars: int = 15000) -> str:
        """Fetch a URL and return its visible text content, truncated to max_chars."""
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
        }
        with httpx.Client(timeout=20, follow_redirects=True) as client:
            resp = client.get(url, headers=headers)
            resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "html.parser")

        # Remove script/style elements
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()

        text = soup.get_text(separator="\n", strip=True)
        return text[:max_chars]

    def extract(self, url: str, page_text: str) -> Opportunity | None:
        """Send page text to Gemini and parse the response into an Opportunity."""
        prompt = EXTRACTION_PROMPT.format(page_text=page_text)

        try:
            response = self.client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
            )
            text = response.text.strip()

            # Strip markdown code fences if present
            if text.startswith("```"):
                text = text.split("\n", 1)[1] if "\n" in text else text[3:]
                if text.endswith("```"):
                    text = text[:-3]
                text = text.strip()

            data = json.loads(text)
        except (json.JSONDecodeError, Exception) as e:
            print(f"[Extractor] Failed to parse Gemini response for {url}: {e}")
            return None

        # Build the Opportunity, handling date parsing
        deadline = None
        if data.get("deadline"):
            try:
                deadline = date.fromisoformat(data["deadline"])
            except ValueError:
                pass

        # Map opportunity_type string to enum
        opp_type_str = (data.get("opportunity_type") or "scholarship").lower()
        if "intern" in opp_type_str:
            opp_type = OpportunityType.INTERNSHIP
        else:
            opp_type = OpportunityType.SCHOLARSHIP

        return Opportunity(
            name=data.get("name") or "Unknown",
            url=url,
            opportunity_type=opp_type,
            deadline=deadline,
            eligibility=data.get("eligibility") or [],
            award_amount=data.get("award_amount"),
            description=data.get("description") or "",
            source="Google Search",
        )

    def run(self, search_result: SearchResult) -> Opportunity | None:
        """Full pipeline for one result: fetch → extract → return Opportunity."""
        try:
            page_text = self.fetch_page_text(search_result.url)
        except Exception as e:
            print(f"[Extractor] Failed to fetch {search_result.url}: {e}")
            return None

        return self.extract(search_result.url, page_text)