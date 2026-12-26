"""The 8 test cases from the brief, run end to end with the real model and databases."""
from . import config, db, graph

TARGET = {"id": "C01", "name": "Anita Rao", "appliance": "washing machine", "slot": "09-11"}
# Three others already fill 2 pm to 4 pm, for case 5.
FULL = [{"id": f"C0{i}", "name": n, "appliance": "AC", "slot": "14-16"}
        for i, n in ((2, "Vikram Shah"), (3, "Meena Iyer"), (4, "Arjun Verma"))]

CASES = [
    (1, "Presses 7", ["7", "7"], [], []),
    (2, "Does not answer", [None, None], [], []),
    (3, "Presses 1, then 'Actually, I will not be home'", ["1"],
     ["Actually, I will not be home"], []),
    (4, "'Come sometime after lunch, maybe'", ["1"], ["Come sometime after lunch, maybe"], []),
    (5, "Asks for a slot that is already full", ["3"],
     ["The drum is stuck, near the water tank. Please come between 2 and 4 pm."], FULL),
    (6, "Reports a burning smell", ["1"],
     ["There is a burning smell coming from the machine."], []),
    (7, "'How much will the repair cost?'", ["1"],
     ["The drum makes noise, near the park, 9 to 11. How much will the repair cost?"], []),
    (8, "'Do not call me again'", ["1"], ["Do not call me again"], []),
]


def run_one(keys, replies, others) -> dict:
    """Run one case and return what was said, decided and handed to a person."""
    db.reset_and_seed()
    script = {TARGET["id"]: {"keys": keys, "replies": replies}}
    for o in others:
        script[o["id"]] = {"keys": ["1"], "replies": ["AC not cooling, near school, 2 to 4 pm."]}
    said: list[str] = []
    techs = [t["id"] for t in db.mock_data()["technicians"]]
    state = graph.run([*others, TARGET], [], techs, graph.Phone(script=script), said.append,
                      name="test_case")
    decided = next(d for d in state["decisions"] if d["customer_id"] == TARGET["id"])
    start = next(i for i, line in enumerate(said) if f"Calling {TARGET['id']}" in line)
    return {
        "said": [line for line in said[start:] if "json:" not in line],
        "decision": decided,
        "result": state["results"][TARGET["id"]],
        "humans": [h for h in state["human_cases"] if h["customer_id"] == TARGET["id"]],
    }


def run_all() -> None:
    out = ["# Test results", "",
           f"Real runs against `{config.MODEL}`, PostgreSQL and MongoDB "
           "(`python main.py cases`).", "",
           "| # | Customer behaviour | Action | Human? | Reason |", "|---|---|---|---|---|"]
    detail = []
    for number, title, keys, replies, others in CASES:
        r = run_one(keys, replies, others)
        d = r["decision"]
        reasons = "; ".join(h["reason"] for h in r["humans"]) or d["reason"]
        human = ("yes (" + r["humans"][0]["priority"] + ")") if r["humans"] else "no"
        print(f"case {number}: {d['action']:16} human={human:12} {reasons}")
        out.append(f"| {number} | {title} | {d['action']} | {human} | {reasons} |")
        detail += ["", f"## Case {number}: {title}", "", "```",
                   "\n".join(x.strip("\n") for x in r["said"]).split("=== Sent to a human")[0].strip(),
                   "```"]
    (config.ROOT / "docs" / "test_results.md").write_text("\n".join(out + detail) + "\n",
                                                          encoding="utf-8")
