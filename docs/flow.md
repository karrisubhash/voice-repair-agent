# Flow diagram

```mermaid
flowchart TD
    S([10 booked visits]) --> N[next_customer]
    N --> C[Calling agent<br/>press 1 / 2 / 3]
    C -- "wrong key: ask again once" --> C
    C -- "no answer: redial once" --> C
    C -- "1 or 3" --> D[Detail agent<br/>Hindi / English to JSON]
    C -- "2, still wrong, still no answer" --> Q{More customers?}
    D -- "asked a question" --> F[FAQ RAG]
    D -- "no question, or do-not-call" --> Q
    F -- "answer not in FAQ: mark for human" --> Q
    Q -- yes --> N
    Q -- no --> E[Decision agent<br/>rules, waiting list]
    E --> P[(PostgreSQL<br/>schedule)]
    E --> M[(MongoDB<br/>decision log)]
    E -- "unclear or urgent" --> H[Human handoff<br/>urgent first]
    E --> Z([End])
    H --> Z
```
