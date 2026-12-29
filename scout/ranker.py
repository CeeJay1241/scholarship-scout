"""Ranker agent — scores extracted opportunities against a student profile using Gemini."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor

from google import genai

from scout.config import GEMINI_API_KEY, GEMINI_MODEL
from scout.models import Opportunity, ScoredOpportunity, StudentProfile


RANKING_PROMPT = """\
You are a scholarship/internship matching assistant. Score how well this opportunity \
matches the student profile on a scale from 0.0 (no match) to 1.0 (perfect match).

Consider:
- Does the student meet the eligibility requirements?
- Does the opportunity align with their major and interests?
- Is the GPA requirement met?
- Is the citizenship/residency requirement met?
- Is it the right type (scholarship vs internship) for what they want?

Student profile:
- Name: {name}
- Major: {major}
- GPA: {gpa}
- Year: {year}
- University: {university}
- Interests: {interests}
- Citizenship: {citizenship}
- Looking for: {target_type}

Opportunity:
- Name: {opp_name}
- Type: {opp_type}
- Deadline: {deadline}
- Eligibility: {eligibility}
- Award: {award}
- Description: {description}

Return ONLY valid JSON with these exact keys — no markdown, no explanation:
{{
  "score": 0.85,
  "reasoning": "One sentence explaining the score."
}}
"""


class RankerAgent:
    """Scores each opportunity against the student profile using Gemini."""

    def __init__(self):
        if not GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY not set — add it to your .env file")
        self.client = genai.Client(api_key=GEMINI_API_KEY)

    def score(self, profile: StudentProfile, opportunity: Opportunity) -> ScoredOpportunity:
        """Score a single opportunity against the profile."""
        prompt = RANKING_PROMPT.format(
            name=profile.name,
            major=profile.major,
            gpa=profile.gpa,
            year=profile.year,
            university=profile.university,
            interests=", ".join(profile.interests) if profile.interests else "general",
            citizenship=profile.citizenship,
            target_type=profile.target_type.value,
            opp_name=opportunity.name,
            opp_type=opportunity.opportunity_type.value,
            deadline=opportunity.deadline or "Not specified",
            eligibility=", ".join(opportunity.eligibility) if opportunity.eligibility else "None listed",
            award=opportunity.award_amount or "Not specified",
            description=opportunity.description,
        )

        try:
            response = self.client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
            )
            text = response.text.strip()

            if text.startswith("```"):
                text = text.split("\n", 1)[1] if "\n" in text else text[3:]
                if text.endswith("```"):
                    text = text[:-3]
                text = text.strip()

            data = json.loads(text)
            score = max(0.0, min(1.0, float(data.get("score", 0.0))))
            reasoning = data.get("reasoning", "")
        except Exception as e:
            print(f"[Ranker] Failed to score {opportunity.name}: {e}")
            score = 0.0
            reasoning = f"Scoring failed: {e}"

        return ScoredOpportunity(
            opportunity=opportunity,
            score=score,
            reasoning=reasoning,
        )

    def run(
        self, profile: StudentProfile, opportunities: list[Opportunity]
    ) -> list[ScoredOpportunity]:
        """Score all opportunities in parallel and return them sorted by score (highest first)."""
        with ThreadPoolExecutor(max_workers=min(8, len(opportunities))) as pool:
            scored = list(pool.map(lambda opp: self.score(profile, opp), opportunities))

        scored.sort(key=lambda s: s.score, reverse=True)
        print(f"[Ranker] Scored {len(scored)} opportunities")
        return scored