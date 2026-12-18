"""Tests for the Pydantic models — validates schemas and YAML loading."""

from datetime import date
from pathlib import Path

import pytest
import yaml

from scout.models import Opportunity, OpportunityType, ScoredOpportunity, StudentProfile


def test_student_profile_minimal():
    """A profile with only required fields should use sensible defaults."""
    profile = StudentProfile(name="Test User", major="CS", gpa=3.5, year="junior")
    assert profile.citizenship == "US Citizen"
    assert profile.target_type == OpportunityType.BOTH
    assert profile.interests == []


def test_student_profile_full():
    """A fully populated profile should round-trip cleanly."""
    profile = StudentProfile(
        name="CeeJay Alim",
        major="Computer Science",
        gpa=3.9,
        year="sophomore",
        interests=["AI/ML", "cybersecurity"],
        citizenship="US Citizen",
        target_type=OpportunityType.BOTH,
        university="Howard University",
        graduation_year=2028,
    )
    assert profile.gpa == 3.9
    assert "AI/ML" in profile.interests
    assert profile.university == "Howard University"


def test_student_profile_gpa_validation():
    """GPA outside 0-4 should raise a validation error."""
    with pytest.raises(Exception):
        StudentProfile(name="Bad GPA", major="CS", gpa=5.0, year="senior")


def test_load_profile_from_yaml():
    """The example YAML should parse into a valid StudentProfile."""
    yaml_path = Path(__file__).parent.parent / "examples" / "profile.yaml"
    with open(yaml_path) as f:
        data = yaml.safe_load(f)
    profile = StudentProfile(**data)
    assert profile.name == "CeeJay Alim"
    assert profile.gpa == 3.9
    assert profile.target_type == OpportunityType.BOTH


def test_opportunity_model():
    """An Opportunity with all fields should validate."""
    opp = Opportunity(
        name="UNCF Scholarship",
        url="https://example.com/uncf",
        opportunity_type=OpportunityType.SCHOLARSHIP,
        deadline=date(2027, 3, 15),
        eligibility=["GPA >= 3.0", "US Citizen", "HBCU student"],
        award_amount="$5,000",
        description="Merit-based scholarship for HBCU students.",
        source="Google Search",
    )
    assert opp.deadline == date(2027, 3, 15)
    assert len(opp.eligibility) == 3


def test_scored_opportunity():
    """A ScoredOpportunity wraps an Opportunity with a score."""
    opp = Opportunity(
        name="Google STEP",
        url="https://example.com/step",
        opportunity_type=OpportunityType.INTERNSHIP,
    )
    scored = ScoredOpportunity(
        opportunity=opp,
        score=0.85,
        reasoning="Strong GPA match, CS major aligns with role.",
    )
    assert scored.score == 0.85
    assert scored.opportunity.name == "Google STEP"


def test_scored_opportunity_score_bounds():
    """Score outside 0-1 should raise a validation error."""
    opp = Opportunity(
        name="Test",
        url="https://example.com",
        opportunity_type=OpportunityType.SCHOLARSHIP,
    )
    with pytest.raises(Exception):
        ScoredOpportunity(opportunity=opp, score=1.5)