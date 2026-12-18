"""Shared configuration — loads API keys from .env and exposes constants."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env from project root
load_dotenv(Path(__file__).parent.parent / ".env")

GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
SERPAPI_API_KEY: str = os.getenv("SERPAPI_API_KEY", "")

# Gemini model to use across all agents
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

# How many search results the Searcher should return per query
MAX_SEARCH_RESULTS: int = int(os.getenv("MAX_SEARCH_RESULTS", "10"))

# How many search queries the Searcher generates from a profile
NUM_SEARCH_QUERIES: int = int(os.getenv("NUM_SEARCH_QUERIES", "5"))