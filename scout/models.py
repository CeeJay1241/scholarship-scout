"""Pydantic models for student profiles and opportunity data."""

from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class OpportunityType(str, Enum):
    """What kind of opportunity the student is looking for."""

    SCHOLARSHIP = "scholarship"
    INTERNSHIP = "internship"
    BOTH = "both"


class StudentProfile(BaseModel):
    """Everything an agent needs to know about the student to find matches."""

    name: str = Field(description="Student's full name")
    major: str = Field(description="Current major, e.g. 'Computer Science'")
    gpa: float = Field(ge=0.0, le=4.0, description="Cumulative GPA on a 4.0 scale")
    year: str = Field(description="Class standing: freshman, sophomore, junior, senior")
    interests: list[str] = Field(
        default_factory=list,
        description="Areas of interest, e.g. ['AI/ML', 'cybersecurity', 'web dev']",
    )
    citizenship: str = Field(
        default="US Citizen",
        description="Citizenship or residency status for eligibility filtering",
    )
    target_type: OpportunityType = Field(
        default=OpportunityType.BOTH,
        description="Whether to search for scholarships, internships, or both",
    )
    university: str = Field(default="", description="Current university name")
    graduation_year: Optional[int] = Field(
        default=None, description="Expected graduation year"
    )


class Opportunity(BaseModel):
    """Structured data extracted from a single scholarship or internship page."""

    name: str = Field(description="Name of the scholarship or internship")
    url: str = Field(description="Direct link to the opportunity page")
    opportunity_type: OpportunityType = Field(
        description="Whether this is a scholarship or internship"
    )
    deadline: Optional[date] = Field(
        default=None, description="Application deadline, if found"
    )
    eligibility: list[str] = Field(
        default_factory=list,
        description="List of eligibility requirements extracted from the page",
    )
    award_amount: Optional[str] = Field(
        default=None,
        description="Award amount or salary range as a string, e.g. '$5,000' or '$25/hr'",
    )
    description: str = Field(
        default="", description="Brief description of the opportunity"
    )
    source: str = Field(
        default="", description="Where this opportunity was found, e.g. 'Google Search'"
    )


class ScoredOpportunity(BaseModel):
    """An opportunity with a relevance score from the Ranker agent."""

    opportunity: Opportunity
    score: float = Field(
        ge=0.0, le=1.0, description="Fit score between 0 (no match) and 1 (perfect match)"
    )
    reasoning: str = Field(
        default="", description="Why the Ranker gave this score"
    )