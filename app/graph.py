"""The three agents as one LangGraph graph.

next_customer -> calling -> detail -> faq -> (next_customer ... ) -> decision -> human_handoff
"""
from typing import Any, Callable, TypedDict

from langgraph.graph import END, START, StateGraph

from . import config, db, rag
from .agents import calling, decision, detail


class State(TypedDict, total=False):
    queue: list[dict]                  # customers still to call
    customers: list[dict]              # everyone with a booking
    waiting: list[dict]
    technicians: list[str]
    current: dict
    results: dict[str, dict]
    schedule: list[dict]
    human_cases: list[dict]
    decisions: list[dict]


class Phone:
    """Where keypresses and replies come from. Swap this class for Twilio or Exotel."""

    def __init__(self, script: dict | None = None, ask: Callable[[str], str] | None = None):
        self.script = {k: {"keys": list(v["keys"]), "replies": list(v["replies"])}
                       for k, v in (script or {}).items()}
        self.ask = ask

    def key(self, cid: str, prompt: str) -> str | None:
        if self.ask:
            return self.ask(f"{prompt}\n  key (Enter = no answer): ") or None
        keys = self.script.get(cid, {}).get("keys", [])
        return keys.pop(0) if keys else None

    def reply(self, cid: str, prompt: str) -> str:
        if self.ask:
            return self.ask(f"{prompt}\n  you: ")
        replies = self.script.get(cid, {}).get("replies", [])
        return replies.pop(0) if replies else ""


def build_graph(phone: Phone, say: Callable[[str], None] = print):
    def next_customer(state: State) -> dict[str, Any]:
        queue = list(state["queue"])
        current = queue.pop(0)
        say(f"\n--- Calling {current['id']} {current['name']} ({current['appliance']}) ---")
        return {"queue": queue, "current": current}

    def calling_agent(state: State) -> dict:
        cid = state["current"]["id"]
        transcript, dials, bad_keys, outcome = [], 1, 0, "no_answer"
        attempt = 0
        while True:
            attempt += 1
            key = phone.key(cid, calling.MENU)
            outcome = calling.classify_key(key)
            db.save_call(cid, attempt, key, outcome)
            transcript += [{"agent": calling.MENU}, {"customer_key": key},
                           {"agent": calling.REPLIES[outcome]}]
            say(f"  key={key!r} -> {outcome}: {calling.REPLIES[outcome]}")
            if outcome == "wrong_key":
                bad_keys += 1
                if bad_keys < config.MAX_KEY_ATTEMPTS:
                    continue
            elif outcome == "no_answer":
                if dials < config.MAX_DIAL_ATTEMPTS:
                    dials += 1
                    continue
            break
        db.log("transcript", cid, turns=transcript)
        return {"results": {**state["results"], cid: {"outcome": outcome}}}

    def detail_agent(state: State) -> dict:
        c = state["current"]
        cid = c["id"]
        prompt = detail.QUESTIONS.format(appliance=c["appliance"])
        reply = phone.reply(cid, prompt)
        say(f"  agent: {prompt}\n  customer: {reply or '(silence)'}")
        result = dict(state["results"][cid])
        if not reply.strip():
            result.update(error="no details given")
        else:
            try:
                data = detail.extract_details(reply).model_dump()
                result.update(data)
                db.log("extraction", cid, reply=reply, data=data)
                say(f"  json: {data}")
            except Exception as exc:      # model down or bad output: a person takes over
                result.update(error=type(exc).__name__)
                # The safety patterns still work without the model.
                result.update(urgent=bool(detail.URGENT.search(reply)),
                              do_not_call=bool(detail.DO_NOT_CALL.search(reply)))
                say(f"  extraction failed ({type(exc).__name__}); sending to a person")
        if result.get("urgent"):
            say("  agent: Please switch the appliance off and unplug it. "
                "Our team will call you right away.")
        if result.get("do_not_call"):
            with db.pg() as conn:
                conn.execute("UPDATE customers SET do_not_call = TRUE WHERE id = %s", (cid,))
            say("  agent: Understood. We will not call you again.")
        elif result.get("urgent"):
            pass
        elif result.get("not_available"):
            say("  agent: Noted, we will not send a technician. Our team will call to rebook.")
        elif result.get("time_is_vague") or result.get("error"):
            say("  agent: Thank you. Our team will call you to confirm the time.")
        else:
            say("  agent: Thank you, we have noted your details.")
        db.log("transcript", cid, turns=[{"agent": prompt}, {"customer": reply}])
        return {"results": {**state["results"], cid: result}}

    def faq_agent(state: State) -> dict:
        cid = state["current"]["id"]
        result = dict(state["results"][cid])
        question = result["question"]
        try:
            found = rag.answer(question)
        except Exception as exc:
            found = {"answerable": False, "answer": "", "context": [], "error": type(exc).__name__}
        if found["answerable"]:
            say(f"  agent: {found['answer']}")
        else:
            say("  agent: I do not have that information. A team member will get back to you.")
            result["unanswered"] = [question]
        db.log("faq", cid, question=question, **found)
        return {"results": {**state["results"], cid: result}}

    def decision_agent(state: State) -> dict:
        rows, humans, decisions = decision.plan(
            state["customers"], state["results"], state["waiting"], state["technicians"])
        with db.pg() as conn, conn.transaction():
            conn.execute("DELETE FROM schedule WHERE visit_date = %s", (config.VISIT_DATE,))
            for r in rows:
                conn.execute(
                    "INSERT INTO schedule (visit_date, slot, technician_id, customer_id, status, "
                    "reason) VALUES (%s,%s,%s,%s,%s,%s)",
                    (config.VISIT_DATE, r["slot"], r["technician_id"], r["customer_id"],
                     r["status"], r["reason"]))
            for d in decisions:
                conn.execute("UPDATE visits SET status = %s WHERE customer_id = %s",
                             (d["action"], d["customer_id"]))
        for d in decisions:
            db.log("decision", d["customer_id"],
                   **{k: v for k, v in d.items() if k != "customer_id"})
        return {"schedule": rows, "human_cases": humans, "decisions": decisions}

    def human_handoff(state: State) -> dict:
        say("\n=== Sent to a human ===")
        for h in state["human_cases"]:
            say(f"  [{h['priority']}] {h['customer_id']}: {h['reason']}")
        return {}

    def after_start(state: State) -> str:
        return "next_customer" if state["queue"] else "decision"

    def after_call(state: State) -> str:
        outcome = state["results"][state["current"]["id"]]["outcome"]
        return "detail" if outcome in ("confirm", "reschedule") else after_start(state)

    def after_detail(state: State) -> str:
        result = state["results"][state["current"]["id"]]
        # No upselling to someone who is in danger or asked us to stop.
        if result.get("question") and not result.get("do_not_call"):
            return "faq"
        return after_start(state)

    def after_decision(state: State) -> str:
        return "human_handoff" if state["human_cases"] else END

    g = StateGraph(State)
    g.add_node("next_customer", next_customer)
    g.add_node("calling", calling_agent)
    g.add_node("detail", detail_agent)
    g.add_node("faq", faq_agent)
    g.add_node("decision", decision_agent)
    g.add_node("human_handoff", human_handoff)
    g.add_conditional_edges(START, after_start, ["next_customer", "decision"])
    g.add_edge("next_customer", "calling")
    g.add_conditional_edges("calling", after_call, ["detail", "next_customer", "decision"])
    g.add_conditional_edges("detail", after_detail, ["faq", "next_customer", "decision"])
    g.add_conditional_edges("faq", after_start, ["next_customer", "decision"])
    g.add_conditional_edges("decision", after_decision, ["human_handoff", END])
    g.add_edge("human_handoff", END)
    return g.compile()


def initial_state(customers: list[dict], waiting: list[dict], technicians: list[str]) -> State:
    return {"queue": list(customers), "customers": customers, "waiting": waiting,
            "technicians": technicians, "results": {}, "schedule": [], "human_cases": [],
            "decisions": []}


def run(customers, waiting, technicians, phone, say=print, name="confirmation_calls") -> State:
    graph = build_graph(phone, say)
    return graph.invoke(initial_state(customers, waiting, technicians),
                        {"recursion_limit": 200, "run_name": name})
