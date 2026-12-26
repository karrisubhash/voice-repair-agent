"""Fast tests for the rules. They need no model and no database."""
import psycopg
import pytest

from app import config, rag
from app.agents import calling, decision, detail
from app.schemas import Extraction

TECHS = ["T1", "T2", "T3"]


def cust(i, slot="09-11"):
    return {"id": f"C{i}", "slot": slot}


@pytest.mark.parametrize("key,outcome", [
    ("1", "confirm"), ("2", "cancel"), ("3", "reschedule"), ("7", "wrong_key"), (None, "no_answer")])
def test_keys(key, outcome):
    assert calling.classify_key(key) == outcome


@pytest.mark.parametrize("text", ["There is a burning smell", "AC से धुआं आ रहा है", "current lag raha hai"])
def test_safety_words_force_urgent(text):
    assert detail.apply_safety_rules(text, Extraction()).urgent


@pytest.mark.parametrize("text", ["Do not call me again", "don't call", "call mat karo"])
def test_do_not_call(text):
    assert detail.apply_safety_rules(text, Extraction()).do_not_call


def test_technician_slot_is_never_booked_twice():
    customers = [cust(i) for i in range(5)]
    results = {c["id"]: {"outcome": "confirm"} for c in customers}
    rows, humans, _ = decision.plan(customers, results, [], TECHS)
    assert len({(r["slot"], r["technician_id"]) for r in rows}) == len(rows) == 3


def test_cancel_frees_a_place_for_the_waiting_list():
    customers = [cust(1), cust(2), cust(3)]
    results = {"C1": {"outcome": "cancel"}, "C2": {"outcome": "confirm"}, "C3": {"outcome": "confirm"}}
    rows, _, _ = decision.plan(customers, results, [{"id": "W1", "slot": "09-11"}], TECHS)
    assert [r["status"] for r in rows if r["customer_id"] == "W1"] == ["waitlist_to_confirm"]


def test_urgent_case_is_first_in_the_human_queue():
    customers = [cust(1), cust(2)]
    results = {"C1": {"outcome": "no_answer"}, "C2": {"outcome": "confirm", "urgent": True}}
    _, humans, _ = decision.plan(customers, results, [], TECHS)
    assert humans[0]["customer_id"] == "C2"


def test_price_list_is_retrieved():
    assert "Visit charge" in rag.retrieve("what is the visit charge")[0]


def test_database_rejects_a_double_booking():
    from app import db
    try:
        db.reset_and_seed()
    except Exception:
        pytest.skip("databases are not running")
    insert = ("INSERT INTO schedule (visit_date, slot, technician_id, customer_id, status, reason) "
              "VALUES (%s,'09-11','T1',%s,'confirmed','x')")
    with db.pg() as conn:
        conn.execute(insert, (config.VISIT_DATE, "C01"))
        with pytest.raises(psycopg.errors.UniqueViolation):
            conn.execute(insert, (config.VISIT_DATE, "C02"))
