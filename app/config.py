import os
from datetime import date, timedelta
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

POSTGRES_URL = os.getenv("POSTGRES_URL", "postgresql://agent:agent@localhost:5439/repair")
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27019")
MONGO_DB = os.getenv("MONGO_DB", "repair_calls")
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

VISIT_DATE = date.today() + timedelta(days=1)

# One technician can do one visit per slot: 3 technicians x 4 slots = 12 places.
SLOTS = {
    "09-11": "9 am to 11 am",
    "11-13": "11 am to 1 pm",
    "14-16": "2 pm to 4 pm",
    "16-18": "4 pm to 6 pm",
}
MAX_KEY_ATTEMPTS = 2
MAX_DIAL_ATTEMPTS = 2
