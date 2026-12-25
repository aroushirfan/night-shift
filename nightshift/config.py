"""All the settings and safety limits in one place."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
DEMO = ROOT / "data" / "demo_night.json"

# The satellites the crew looks after. All are real small satellites, most from universities.
FLEET = {
    43804: ("Suomi-100", "Finland"),
    66778: ("Foresail-1 Prime", "Finland"),
    27844: ("CUTE-1", "Japan"),
    27848: ("Cubesat XI-IV", "Japan"),
    35932: ("SwissCube", "Switzerland"),
    56743: ("NextSat-2", "South Korea"),
    40974: ("BisonSat", "United States"),
    41603: ("LAPAN-A3", "Indonesia"),
    40012: ("UniSat-6", "Italy"),
    60531: ("HYPSO-2", "Norway"),
}

# NASA's CARA team says a collision chance above 1 in 10,000,000 deserves attention and
# above 1 in 10,000 calls for action (https://www.nasa.gov/cara/). They use precise data.
# We only have the public WORST-CASE chance, so using the same limits makes us more careful.
ATTENTION = 1e-7
SERIOUS = 1e-4
CLEARED_TIMES = 3        # newer orbits must miss by this many times the likely error
WAKE_HOURS = 48          # serious and this close in time: a human must be told

MAX_CASES = 10           # how many warnings the AI crew reads per night
MAX_TOOL_ROUNDS = 1      # how many times the Doubter may look something up
MAX_LLM_CALLS = 36       # hard stop per night (the free key allows about 100 a day)
MAX_LLM_TOKENS = 60_000  # hard stop per night

# Rule of thumb for how wrong a public orbit can be. Not a measurement.
ERROR_AT_START_KM = 1.0
ERROR_PER_DAY_KM = 1.5
BODY_RADIUS_KM = 0.01    # both objects together, a typical small-satellite guess

LLM_MODEL = os.environ.get("LLM_MODEL", "openai/gpt-oss-120b")
LLM_BASE_URL = os.environ.get("LLM_BASE_URL", "https://api.groq.com/openai/v1")
