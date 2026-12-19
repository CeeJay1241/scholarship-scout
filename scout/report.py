"""Report generator — turns scored opportunities into a Markdown report."""

from __future__ import annotations

from datetime import datetime

from scout.models import ScoredOpportunity, StudentProfile


def generate_report(
    profile: StudentProfile,
    scored: list[ScoredOpportunity],
) -> str:
    """Build a Markdown report with a summary table and detailed entries."""
    lines: list[str] = []

    # Header
    lines.append(f"# Scholarship & Internship Scout Report")
    lines.append(f"")
    lines.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append(f"**Student:** {profile.name}")
    lines.append(f"**Major:** {profile.major} | **GPA:** {profile.gpa} | **Year:** {profile.year}")
    lines.append(f"**University:** {profile.university}")
    lines.append(f"**Interests:** {', '.join(profile.interests) if profile.interests else 'N/A'}")
    lines.append(f"")

    if not scored:
        lines.append("*No opportunities found matching your profile.*")
        return "\n".join(lines)

    # Summary table
    lines.append(f"## Summary ({len(scored)} opportunities found)")
    lines.append(f"")
    lines.append("| # | Name | Type | Deadline | Award | Score |")
    lines.append("|---|------|------|----------|-------|-------|")

    for i, s in enumerate(scored, 1):
        opp = s.opportunity
        deadline = str(opp.deadline) if opp.deadline else "N/A"
        award = opp.award_amount or "N/A"
        score_pct = f"{s.score:.0%}"
        lines.append(f"| {i} | {opp.name} | {opp.opportunity_type.value} | {deadline} | {award} | {score_pct} |")

    lines.append("")

    # Detailed entries
    lines.append("## Detailed Results")
    lines.append("")

    for i, s in enumerate(scored, 1):
        opp = s.opportunity
        lines.append(f"### {i}. {opp.name}")
        lines.append(f"")
        lines.append(f"- **Type:** {opp.opportunity_type.value}")
        lines.append(f"- **Score:** {s.score:.0%}")
        lines.append(f"- **Deadline:** {opp.deadline or 'Not specified'}")
        lines.append(f"- **Award:** {opp.award_amount or 'Not specified'}")
        lines.append(f"- **Link:** [{opp.url}]({opp.url})")
        lines.append(f"")

        if opp.eligibility:
            lines.append(f"**Eligibility:**")
            for req in opp.eligibility:
                lines.append(f"- {req}")
            lines.append("")

        if opp.description:
            lines.append(f"**Description:** {opp.description}")
            lines.append("")

        lines.append(f"**Why this score:** {s.reasoning}")
        lines.append("")
        lines.append("---")
        lines.append("")

    return "\n".join(lines)