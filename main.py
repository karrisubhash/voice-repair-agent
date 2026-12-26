"""Command line entry point.

  python main.py run            call all 10 mock customers and build the schedule
  python main.py call C01       you play one customer by typing
  python main.py cases          run the 8 test cases and write docs/test_results.md
  python main.py show           the SQL schedule query and the MongoDB human-case query
  python main.py fail           a run with a broken model name, for the failed trace
"""
import argparse
import sys

from app import cases, config, db, graph


def base():
    data = db.mock_data()
    return data, [t["id"] for t in data["technicians"]]


def show() -> None:
    print("\n=== PostgreSQL: tomorrow's schedule by technician ===")
    print(db.SCHEDULE_BY_TECHNICIAN.strip())
    with db.pg() as conn:
        for r in conn.execute(db.SCHEDULE_BY_TECHNICIAN, (config.VISIT_DATE,)):
            print(f"{r['technician']:7} {r['slot']}  {r['customer']:13} {r['status']:20} "
                  f"{r['reason']}")
    print("\n=== MongoDB: one saved document ===")
    print(db.mongo().events.find_one({"type": "extraction"}, {"_id": 0}))
    print(f"\n=== MongoDB: db.events.find({db.HUMAN_CASES_QUERY}) ===")
    for d in db.mongo().events.find(db.HUMAN_CASES_QUERY, {"_id": 0}):
        print(f"{d['customer_id']}: {d['reason']}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["run", "call", "cases", "show", "fail"])
    parser.add_argument("customer", nargs="?", default="C01")
    args = parser.parse_args()

    if args.command == "show":
        return show()
    if args.command == "cases":
        return cases.run_all()

    data, techs = base()
    db.reset_and_seed()
    if args.command == "run":
        graph.run(data["customers"], data["waiting_list"], techs,
                  graph.Phone(script=data["call_script"]))
        show()
    elif args.command == "call":
        one = [c for c in data["customers"] if c["id"] == args.customer.upper()]
        if not one:
            parser.error("unknown customer id (C01 to C10)")
        graph.run(one, [], techs, graph.Phone(ask=input), name="interactive_call")
        show()
    else:
        config.MODEL = "model-that-does-not-exist"
        graph.run(data["customers"][:1], [], techs,
                  graph.Phone(script=data["call_script"]), name="failed_run_demo")


if __name__ == "__main__":
    main()
