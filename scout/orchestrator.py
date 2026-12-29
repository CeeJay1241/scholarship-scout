"""Orchestrator — coordinates Searcher, Extractor, and Ranker agents."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from scout.models import Opportunity, ScoredOpportunity, StudentProfile
from scout.searcher import SearcherAgent
from scout.extractor import ExtractorAgent
from scout.ranker import RankerAgent
from scout.report import generate_report


class Orchestrator:
    """Runs the full pipeline: search → extract → rank → report."""

    def __init__(self):
        self.searcher = SearcherAgent()
        self.extractor = ExtractorAgent()
        self.ranker = RankerAgent()

    def run(self, profile: StudentProfile, output_path: str | None = None) -> str:
        """Execute the full pipeline and return the Markdown report."""
        # 1. Search
        print("\n=== Phase 1: Searching ===")
        search_results = self.searcher.run(profile)

        if not search_results:
            print("[Orchestrator] No search results found.")
            return generate_report(profile, [])

        # 2. Extract (parallel)
        print(f"\n=== Phase 2: Extracting ({len(search_results)} pages) ===")
        opportunities: list[Opportunity] = []
        with ThreadPoolExecutor(max_workers=min(8, len(search_results))) as pool:
            futures = {pool.submit(self.extractor.run, r): r for r in search_results}
            for future in futures:
                result = futures[future]
                print(f"  {result.title[:60]}...")
                opp = future.result()
                if opp:
                    opportunities.append(opp)

        print(f"[Orchestrator] Extracted {len(opportunities)} opportunities from {len(search_results)} pages")

        if not opportunities:
            return generate_report(profile, [])

        # 3. Deduplicate by name (case-insensitive)
        seen_names: set[str] = set()
        unique_opps: list[Opportunity] = []
        for opp in opportunities:
            key = opp.name.lower().strip()
            if key not in seen_names:
                seen_names.add(key)
                unique_opps.append(opp)

        print(f"[Orchestrator] {len(unique_opps)} unique after dedup (removed {len(opportunities) - len(unique_opps)})")

        # 4. Rank (parallel)
        print(f"\n=== Phase 3: Ranking ===")
        scored: list[ScoredOpportunity] = self.ranker.run(profile, unique_opps)

        # 5. Generate report
        print(f"\n=== Phase 4: Generating Report ===")
        report = generate_report(profile, scored)

        # 6. Save if path given
        if output_path:
            with open(output_path, "w") as f:
                f.write(report)
            print(f"[Orchestrator] Report saved to {output_path}")

        return report