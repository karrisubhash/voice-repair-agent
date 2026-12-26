# Voice AI agent for repair visit confirmation

Calls customers (text simulation), confirms tomorrow's visit, collects details in Hindi or
English and builds the technician schedule. All data is mock. No real number is dialled.

## Setup
Needs Python 3.11+, Docker and a free Groq API key.

```powershell
docker compose up -d --wait
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # add GROQ_API_KEY and LANGSMITH_API_KEY
```

## Run
| Command | What it does |
|---|---|
| `python main.py run` | Calls all 10 customers, builds the schedule, prints both database queries |
| `python main.py call C01` | You type the key and the reply yourself |
| `python main.py cases` | Runs the 8 test cases and writes [docs/test_results.md](docs/test_results.md) |
| `python main.py show` | SQL schedule by technician and MongoDB human cases |
| `python main.py fail` | A deliberately broken run (wrong model name) for the failed trace |
| `python -m pytest` | Tests for the fixed rules |

## LangSmith traces
- [Successful run, all 10 customers](https://aws.smith.langchain.com/public/0dde99eb-efc1-4135-ab9c-a3253e1c211e/r)
- [Failed run, model unavailable](https://aws.smith.langchain.com/public/c8a15f2f-f1e7-4ee0-b93e-58b117a74e77/r).
  The model call fails (red nodes), and the graph still finishes by handing the customer to a person.

## How it works
[Flow diagram](docs/flow.md) · [Integration design](docs/integration_design.md) ·
[Fine-tuning samples](data/finetune_samples.jsonl)

| Part | File | Model used? |
|---|---|---|
| Calling agent | `app/agents/calling.py` | No. A keypress has one meaning |
| Detail agent | `app/agents/detail.py` | Yes, structured output into `app/schemas.py` |
| FAQ (RAG) | `app/rag.py`, `data/faq.md` | BM25 retrieval, then a grounded answer |
| Decision agent | `app/agents/decision.py` | No. Rules, so every choice is repeatable |
| Graph | `app/graph.py` | LangGraph state, conditional routing, human handoff |

## Decisions worth knowing
- **Safety and do-not-call do not depend on the model.** Fixed patterns can switch these flags
  on, never off, and still work if the model is down.
- **Unclear is not confirmed.** No answer, wrong key or a vague time keeps the technician place
  (`held_for_human`) until a person checks.
- **The latest statement wins.** Press 1 followed by "I will not be home" releases the slot.
- **A full slot is never overbooked.** The customer goes to a person with the open slots listed.
- **Waiting-list customers are not marked confirmed.** They show `waitlist_to_confirm`.
- **The handoff is a queue, not a pause.** The night batch finishes and lists the cases,
  urgent first.

## Why two databases
**PostgreSQL** holds customers, visits, technicians, the waiting list, call responses and the
schedule. These have relations and rules that must never break:
`UNIQUE (visit_date, slot, technician_id)` stops a technician slot being booked twice, even if
the code has a bug. The schedule query is in `app/db.py`.

**MongoDB** holds transcripts, extracted JSON and decision logs, in the `events` collection.
Their shape varies per call and changes when the prompt changes, and they are written once and
read back whole. Cases sent to a person:
`db.events.find({type: "decision", needs_human: true})`.

## Limits
- Text simulation only. `Phone` in `app/graph.py` is the single place to connect Twilio or Exotel.
- Calls run one after another, and the schedule is built once all calls finish. In production an
  urgent case must raise a ticket during the call.
- Retrieval is keyword based, which suits a short list; a large one would need embeddings.
- A waiting-list customer only gets their preferred slot.
- An unanswered redial happens at once, not after a delay.

Built with help from AI coding tools.
