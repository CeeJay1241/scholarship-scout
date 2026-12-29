"""Searcher agent — generates queries from a student profile and finds opportunities."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor, as_completed

import httpx
from google import genai

from scout.config import GEMINI_API_KEY, GEMINI_MODEL, SERPAPI_API_KEY, MAX_SEARCH_RESULTS, NUM_SEARCH_QUERIES
from scout.models import StudentProfile, OpportunityType


QUERY_GENERATION_PROMPT = """\
You are a search query generator for finding scholarships and internships.

Given this student profile, generate exactly {num_queries} diverse Google search queries \
that would find relevant {target} opportunities. Each query should target a different \
angle (major-specific, university-specific, demographic, interest-based, general).

Student profile:
- Name: {name}
- Major: {major}
- GPA: {gpa}
- Year: {year}
- University: {university}
- Interests: {interests}
- Citizenship: {citizenship}

Return ONLY a JSON array of strings — no markdown, no explanation.
Example: ["query one", "query two", "query three"]
"""


class SearchResult:
    """A single result from a web search."""

    def __init__(self, title: str, url: str, snippet: str = ""):
        self.title = title
        self.url = url
        self.snippet = snippet

    def __repr__(self) -> str:
        return f"SearchResult(title={self.title!r}, url={self.url!r})"


class SearcherAgent:
    """Generates search queries from a profile, then hits SerpAPI to find opportunities."""

    def __init__(self):
        if not GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY not set — add it to your .env file")
        self.client = genai.Client(api_key=GEMINI_API_KEY)

    def generate_queries(self, profile: StudentProfile) -> list[str]:
        """Use Gemini to turn a student profile into targeted search queries."""
        target = {
            OpportunityType.SCHOLARSHIP: "scholarship",
            OpportunityType.INTERNSHIP: "internship",
            OpportunityType.BOTH: "scholarship and internship",
        }[profile.target_type]

        prompt = QUERY_GENERATION_PROMPT.format(
            num_queries=NUM_SEARCH_QUERIES,
            target=target,
            name=profile.name,
            major=profile.major,
            gpa=profile.gpa,
            year=profile.year,
            university=profile.university,
            interests=", ".join(profile.interests) if profile.interests else "general",
            citizenship=profile.citizenship,
        )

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

        return json.loads(text)

    def search(self, query: str) -> list[SearchResult]:
        """Run a single query against SerpAPI and return structured results."""
        if not SERPAPI_API_KEY:
            raise ValueError("SERPAPI_API_KEY not set — add it to your .env file")

        params = {
            "q": query,
            "api_key": SERPAPI_API_KEY,
            "engine": "google",
            "num": MAX_SEARCH_RESULTS,
        }

        with httpx.Client(timeout=30) as client:
            resp = client.get("https://serpapi.com/search", params=params)
            resp.raise_for_status()
            data = resp.json()

        results = []
        for item in data.get("organic_results", []):
            results.append(
                SearchResult(
                    title=item.get("title", ""),
                    url=item.get("link", ""),
                    snippet=item.get("snippet", ""),
                )
            )
        return results

    def run(self, profile: StudentProfile) -> list[SearchResult]:
        """Full pipeline: generate queries → search each in parallel → deduplicate by URL."""
        queries = self.generate_queries(profile)
        seen_urls: set[str] = set()
        all_results: list[SearchResult] = []

        with ThreadPoolExecutor(max_workers=min(5, len(queries))) as pool:
            futures = {pool.submit(self.search, q): q for q in queries}
            for future in as_completed(futures):
                query = futures[future]
                try:
                    results = future.result()
                    for r in results:
                        if r.url not in seen_urls:
                            seen_urls.add(r.url)
                            all_results.append(r)
                except Exception as e:
                    print(f"[Searcher] Query failed: {query!r} — {e}")

        print(f"[Searcher] {len(queries)} queries → {len(all_results)} unique results")
        return all_results