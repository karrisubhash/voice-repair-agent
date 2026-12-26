"""PostgreSQL holds the business records. MongoDB holds the conversation documents."""
import json
from datetime import datetime, timezone
from functools import lru_cache

import psycopg
from psycopg.rows import dict_row
from pymongo import MongoClient

from . import config

SCHEDULE_BY_TECHNICIAN = """
SELECT t.name AS technician, s.slot, c.name AS customer, s.status, s.reason
FROM schedule s
JOIN technicians t ON t.id = s.technician_id
JOIN customers   c ON c.id = s.customer_id
WHERE s.visit_date = %s
ORDER BY t.name, s.slot
"""

HUMAN_CASES_QUERY = {"type": "decision", "needs_human": True}


def mock_data() -> dict:
    return json.loads((config.ROOT / "data" / "mock.json").read_text(encoding="utf-8"))


def pg():
    return psycopg.connect(config.POSTGRES_URL, row_factory=dict_row, autocommit=True)


@lru_cache(maxsize=1)
def mongo():
    return MongoClient(config.MONGO_URL, serverSelectionTimeoutMS=5000)[config.MONGO_DB]


def reset_and_seed() -> None:
    data = mock_data()
    with pg() as conn:
        conn.execute((config.ROOT / "app" / "schema.sql").read_text())
        for t in data["technicians"]:
            conn.execute("INSERT INTO technicians VALUES (%s, %s)", (t["id"], t["name"]))
        for c in data["customers"] + data["waiting_list"]:
            conn.execute("INSERT INTO customers (id, name) VALUES (%s, %s)", (c["id"], c["name"]))
        for c in data["customers"]:
            conn.execute(
                "INSERT INTO visits (customer_id, appliance, visit_date, slot) VALUES (%s,%s,%s,%s)",
                (c["id"], c["appliance"], config.VISIT_DATE, c["slot"]),
            )
        for w in data["waiting_list"]:
            conn.execute(
                "INSERT INTO waiting_list (customer_id, appliance, slot) VALUES (%s,%s,%s)",
                (w["id"], w["appliance"], w["slot"]),
            )
    mongo().events.drop()


def save_call(customer_id: str, attempt: int, key: str | None, outcome: str) -> None:
    with pg() as conn:
        conn.execute(
            "INSERT INTO call_responses (customer_id, attempt, key_pressed, outcome) "
            "VALUES (%s,%s,%s,%s)",
            (customer_id, attempt, key, outcome),
        )


def log(type_: str, customer_id: str, **fields) -> None:
    """One document per transcript, extraction or decision."""
    mongo().events.insert_one(
        {"type": type_, "customer_id": customer_id, "at": datetime.now(timezone.utc), **fields}
    )
