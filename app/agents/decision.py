"""Decision agent: builds tomorrow's schedule with plain rules.

Scheduling must be repeatable and explainable, so there is no model here. `plan` is a pure
function: results of the calls in, schedule rows and human cases out.
"""
from .. import config


def _human(cases: list, cid: str, reason: str, priority: str = "normal") -> None:
    cases.append({"customer_id": cid, "reason": reason, "priority": priority})


def plan(customers: list[dict], results: dict[str, dict], waiting: list[dict],
         technicians: list[str]) -> tuple[list[dict], list[dict], list[dict]]:
    """Return (schedule rows, human cases, one decision per customer)."""
    free = {slot: list(technicians) for slot in config.SLOTS}
    rows: list[dict] = []
    humans: list[dict] = []
    decisions: list[dict] = []

    def book(cid: str, slot: str, status: str, reason: str) -> bool:
        if not free.get(slot):
            return False
        rows.append({"customer_id": cid, "slot": slot, "technician_id": free[slot].pop(0),
                     "status": status, "reason": reason})
        decisions.append({"customer_id": cid, "action": status, "slot": slot, "reason": reason,
                          "needs_human": False})
        return True

    def note(cid: str, action: str, reason: str, needs_human: bool, priority="normal") -> None:
        decisions.append({"customer_id": cid, "action": action, "slot": None, "reason": reason,
                          "needs_human": needs_human})
        if needs_human:
            _human(humans, cid, reason, priority)

    def hold(cid: str, slot: str, reason: str, priority="normal") -> None:
        """Keep the technician place while a person checks, so nobody else takes it."""
        if book(cid, slot, "held_for_human", reason):
            decisions[-1]["needs_human"] = True
            _human(humans, cid, reason, priority)
        else:
            note(cid, "human", reason, True, priority)

    moves = []
    # Pass 1: everyone who stays in the slot they booked, urgent cases first.
    ordered = sorted(customers, key=lambda c: not results.get(c["id"], {}).get("urgent"))
    for c in ordered:
        cid, r = c["id"], results.get(c["id"], {})
        outcome = r.get("outcome", "no_answer")
        wanted = r.get("preferred_slot")
        if r.get("urgent"):
            hold(cid, c["slot"], "Safety risk reported; a person must call back now.", "urgent")
        elif r.get("do_not_call"):
            note(cid, "human", "Asked not to be called; visit needs a written confirmation.", True)
        elif r.get("not_available"):
            note(cid, "human", "Said they will not be home; slot released.", True)
        elif outcome == "cancel":
            note(cid, "cancelled", "Customer pressed 2; slot released.", False)
        elif outcome == "no_answer":
            hold(cid, c["slot"], "No answer after retries; check before sending a technician.")
        elif outcome == "wrong_key":
            hold(cid, c["slot"], "Pressed an invalid key twice; intent is unknown.")
        elif r.get("error"):
            hold(cid, c["slot"], "Could not process the reply automatically.")
        elif r.get("time_is_vague"):
            hold(cid, c["slot"], f"Time is unclear ('{r.get('time_words')}'); confirm the slot.")
        elif outcome == "reschedule" and not wanted:
            note(cid, "human", "Wants another time but named none; old slot released.", True)
        elif wanted and wanted != c["slot"]:
            moves.append((c, wanted))
        else:
            book(cid, c["slot"], "confirmed", "Customer confirmed the booked slot.")

    # Pass 2: moves, after the people who kept their slot are seated.
    for c, wanted in moves:
        label = config.SLOTS[wanted]
        if not book(c["id"], wanted, "confirmed", f"Moved to {label} as requested."):
            open_slots = ", ".join(config.SLOTS[s] for s in free if free[s]) or "none"
            note(c["id"], "human", f"Asked for {label}, which is full; open: {open_slots}.", True)

    # Pass 3: fill what is left from the waiting list, in list order, preferred slot only.
    for w in waiting:
        label = config.SLOTS[w["slot"]]
        if not book(w["id"], w["slot"], "waitlist_to_confirm",
                    f"Fills a free {label} place from the waiting list; confirm by phone."):
            note(w["id"], "stays_waiting", f"No free place at {label}.", False)

    # Customers with a booking who also asked a question the FAQ could not answer.
    for c in customers:
        for q in results.get(c["id"], {}).get("unanswered", []):
            _human(humans, c["id"], f"Question not in FAQ: {q}")
            for d in decisions:
                if d["customer_id"] == c["id"]:
                    d["needs_human"] = True
    humans.sort(key=lambda h: h["priority"] != "urgent")
    return rows, humans, decisions
