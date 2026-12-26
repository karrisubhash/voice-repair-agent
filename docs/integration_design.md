# Integration design: plugging into an existing booking platform

```mermaid
flowchart LR
    B[Booking platform] -- "1. GET /visits?date=tomorrow (evening job)" --> A[Agent service]
    A -- "2. place call, idempotency key = visit_id + attempt" --> T[Twilio / Exotel]
    T -- "3. webhooks: keypress, speech, call status" --> W[Webhook API] --> K[[Queue]] --> A
    A --> PG[(PostgreSQL)]
    A --> MG[(MongoDB)]
    A -- "4. PATCH /visits/id, POST /schedule" --> B
    A -- "5. POST /tickets (urgent first)" --> H[Support desk]
    B -- "webhook: visit changed or cancelled" --> W
```

## APIs and webhooks
| Direction | Endpoint | Use |
|---|---|---|
| Pull | `GET /visits?date=` `GET /technicians` `GET /waitlist` | Load tomorrow's work |
| Push | `PATCH /visits/{id}` | confirmed, cancelled, held |
| Push | `PUT /schedules/{date}` | Final technician plan (safe to repeat) |
| In | `POST /hooks/telephony` | Keypress, speech text, no answer. Signature checked |
| In | `POST /hooks/booking` | Visit changed while we were calling |

## Database tables (PostgreSQL)
`customers(id, do_not_call)`, `visits(customer_id, visit_date, slot, status)`,
`technicians`, `waiting_list(position)`, `call_responses(customer_id, attempt, key_pressed, outcome)`,
`schedule` with `UNIQUE(visit_date, slot, technician_id)` and `UNIQUE(visit_date, customer_id)`.
Production would add `external_id` columns, a `webhook_events(event_id UNIQUE)` table to drop
duplicates and a `human_tickets` table. MongoDB keeps transcripts, extractions and decision logs.

## Failure handling
| Failure | What happens |
|---|---|
| No answer or busy | Redial once, then hold the slot and ask a person |
| Telephony API down | Retry with backoff; after a cut-off time, give staff the uncalled list |
| Model down or bad JSON | Person takes over; safety and do-not-call patterns still apply |
| Duplicate or late webhook | Ignored by `event_id`; status only moves forward |
| Two writers book one slot | The database constraint rejects the second; re-plan |
| Booking platform push fails | Outbox table, retried until accepted |
| Urgent case | Ticket at once during the call, not after the nightly batch |

## Privacy and consent
Say at the start that the call is automated and recorded. Honour do-not-call before every dial.
Delete transcripts after a fixed period.
