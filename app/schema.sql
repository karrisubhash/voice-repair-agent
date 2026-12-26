DROP TABLE IF EXISTS schedule, call_responses, waiting_list, visits, technicians, customers CASCADE;

CREATE TABLE customers (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    do_not_call BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE technicians (
    id   TEXT PRIMARY KEY,
    name TEXT NOT NULL
);

CREATE TABLE visits (
    id          SERIAL PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers(id),
    appliance   TEXT NOT NULL,
    visit_date  DATE NOT NULL,
    slot        TEXT NOT NULL CHECK (slot IN ('09-11','11-13','14-16','16-18')),
    status      TEXT NOT NULL DEFAULT 'booked',
    UNIQUE (customer_id, visit_date)
);

CREATE TABLE waiting_list (
    position    SERIAL PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers(id),
    appliance   TEXT NOT NULL,
    slot        TEXT NOT NULL
);

CREATE TABLE call_responses (
    id          SERIAL PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers(id),
    attempt     INT  NOT NULL,
    key_pressed TEXT,
    outcome     TEXT NOT NULL,
    called_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE schedule (
    id            SERIAL PRIMARY KEY,
    visit_date    DATE NOT NULL,
    slot          TEXT NOT NULL,
    technician_id TEXT NOT NULL REFERENCES technicians(id),
    customer_id   TEXT NOT NULL REFERENCES customers(id),
    status        TEXT NOT NULL,
    reason        TEXT NOT NULL,
    -- The database itself refuses a second booking of the same technician slot.
    CONSTRAINT one_job_per_technician_slot UNIQUE (visit_date, slot, technician_id),
    CONSTRAINT one_job_per_customer_day    UNIQUE (visit_date, customer_id)
);
