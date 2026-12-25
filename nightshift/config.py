"""All the settings and safety limits in one place."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
DEMO = ROOT / "data" / "demo_night.json"

# The satellites the crew looks after: number: (name, country, what it does). All are real and still in the public list.
# Most are small ones from universities. A few famous ones are here too. You can also add more on the page.
FLEET = {
    43804: ("Suomi-100", "Finland", "Made for Finland's 100th birthday"),
    66778: ("Foresail-1 Prime", "Finland", "A research satellite"),
    46496: ("ICEYE-X7", "Finland", "Sees the ground with radar, even at night"),
    27844: ("CUTE-1", "Japan", "One of the first CubeSats, up since 2003"),
    27848: ("Cubesat XI-IV", "Japan", "One of the first CubeSats, up since 2003"),
    28895: ("Cubesat XI-V", "Japan", "Built by students in Tokyo, up since 2005"),
    35932: ("SwissCube", "Switzerland", "Built by students, up since 2009"),
    44874: ("CHEOPS", "Europe", "Studies planets around other stars"),
    43811: ("NextSat-1", "South Korea", "A small science satellite"),
    56743: ("NextSat-2", "South Korea", "A small radar satellite"),
    43782: ("SNUSAT-2", "South Korea", "Built at Seoul National University"),
    40974: ("BisonSat", "United States", "Built at Salish Kootenai College"),
    43815: ("FalconSat-6", "United States", "Built by Air Force Academy cadets"),
    20580: ("Hubble", "United States", "The space telescope, up since 1990"),
    49260: ("Landsat 9", "United States", "Takes pictures of the land"),
    41603: ("LAPAN-A3", "Indonesia", "Takes pictures of the Earth"),
    40012: ("UniSat-6", "Italy", "A small test satellite"),
    47945: ("UniSat-7", "Italy", "A small test satellite"),
    44072: ("PRISMA", "Italy", "Sees the Earth in hundreds of colours"),
    60531: ("HYPSO-2", "Norway", "Looks at the colour of the sea"),
    42828: ("NorSat-2", "Norway", "Keeps track of ships"),
    100610: ("FramSat-1", "Norway", "Built by students"),
    35933: ("BEESAT-1", "Germany", "Built at TU Berlin, up since 2009"),
    42831: ("Flying Laptop", "Germany", "Built at the University of Stuttgart"),
    62616: ("InnoCube", "Germany", "Tests parts that talk without wires"),
    60476: ("QUBE", "Germany", "Tests secret keys made with light"),
    40030: ("DTUSat-2", "Denmark", "Built by students to follow birds"),
    39430: ("GOMX-1", "Denmark", "Listens to aeroplanes"),
    54227: ("MATS", "Sweden", "Studies waves high in the air"),
    39091: ("BRITE-Austria", "Austria", "Watches bright stars"),
    40119: ("BRITE-PL2", "Poland", "Watches bright stars"),
    40020: ("BRITE-CA1", "Canada", "Watches bright stars"),
    35935: ("ITUpSAT1", "Turkey", "Built at Istanbul Technical University"),
    37839: ("Jugnu", "India", "Built at IIT Kanpur"),
    39444: ("FUNcube-1", "United Kingdom", "Sends radio messages to schools"),
    60238: ("ISTSat-1", "Portugal", "Built by students in Lisbon"),
    64530: ("DUTHSat-2", "Greece", "Built at Democritus University"),
    39417: ("ZACube-1", "South Africa", "Built by students in Cape Town"),
    44885: ("FloripaSat-1", "Brazil", "Built by students in Florianopolis"),
    60243: ("ROBUSTA-3A", "France", "Built at the University of Montpellier"),
    62394: ("CroCube", "Croatia", "The first Croatian satellite"),
    55104: ("SharjahSat-1", "United Arab Emirates", "Looks at the sun"),
    39451: ("Swarm B", "Europe", "Measures the Earth's magnetic field"),
    40697: ("Sentinel-2A", "Europe", "Takes pictures of forests and fields"),
    36508: ("CryoSat-2", "Europe", "Measures ice"),
}
MY_FLEET = ROOT / "data" / "fleet.json"      # what was added or switched off on the page
MAX_FLEET = 80
CAN_STEER = {46496, 44874, 49260, 44072, 39451, 40697, 36508}     # these have engines. Most tiny ones do not.

# NASA's CARA team says a collision chance above 1 in 10,000,000 deserves attention and
# above 1 in 10,000 calls for action (https://www.nasa.gov/cara/). They use precise data.
# We only have the public WORST-CASE chance, so using the same limits makes us more careful.
ATTENTION = 1e-7
SERIOUS = 1e-4
CLEARED_TIMES = 3        # newer orbits must miss by this many times the likely error
WAKE_HOURS = 48          # serious and this close in time: a human must be told

MAX_CASES = 6            # how many warnings the AI crew argues about per night
MAX_SHOWN = 20           # how many are shown in all. Urgent ones are always shown, even if there are more
MAX_CHECKS = 24          # how many we calculate again ourselves, to be kind to the data source
TRIES = 2_000            # how many times the Checker tries out where they could really pass
MAX_TOOL_ROUNDS = 1      # how many times the Doubter may look something up
MAX_LLM_CALLS = 36       # hard stop per night (the free key allows about 100 a day)
MAX_LLM_TOKENS = 60_000  # hard stop per night

# Rule of thumb for how wrong a public orbit can be. Not a measurement.
ERROR_AT_START_KM = 1.0
ERROR_PER_DAY_KM = 1.5
BODY_RADIUS_KM = 0.01    # both objects together, a typical small-satellite guess

LLM_MODEL = os.environ.get("LLM_MODEL", "openai/gpt-oss-120b")
LLM_BASE_URL = os.environ.get("LLM_BASE_URL", "https://api.groq.com/openai/v1")
