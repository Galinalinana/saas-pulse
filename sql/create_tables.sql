-- Source database tables. See docs/erd.md for the design.
-- Foreign keys and required fields are deliberately not enforced (see "Design decisions").

CREATE TABLE accounts (
    account_id  INTEGER PRIMARY KEY,
    name        TEXT,
    country     TEXT,
    created_at  TIMESTAMPTZ NOT NULL,
    updated_at  TIMESTAMPTZ NOT NULL
);

CREATE TABLE plans (
    plan_id  INTEGER PRIMARY KEY,
    name        TEXT,
    created_at  TIMESTAMPTZ NOT NULL,
    updated_at  TIMESTAMPTZ NOT NULL
);


CREATE TABLE plan_prices (
    plan_price_id  INTEGER PRIMARY KEY,
    plan_id  INTEGER,
    interval_months  INTEGER,
    price  NUMERIC(10, 2),
    created_at  TIMESTAMPTZ NOT NULL,
    updated_at  TIMESTAMPTZ NOT NULL
);


CREATE TABLE subscriptions (
    subscription_id  INTEGER PRIMARY KEY,
    account_id  INTEGER ,
    plan_price_id  INTEGER ,
    started_at Date,
    canceled_at Date,
    ended_at Date,
    created_at  TIMESTAMPTZ NOT NULL,
    updated_at  TIMESTAMPTZ NOT NULL
);


CREATE TABLE invoices (
    invoice_id  INTEGER PRIMARY KEY,
    subscription_id  INTEGER ,
    period_start DATE,
    period_end DATE,
    amount NUMERIC(10, 2),
    currency TEXT,
    status TEXT,
    created_at  TIMESTAMPTZ NOT NULL,
    updated_at  TIMESTAMPTZ NOT NULL
);


CREATE TABLE payments (
    payment_id  INTEGER PRIMARY KEY,
    invoice_id  INTEGER,
    attempt_number INTEGER,
    attempted_at DATE,
    amount numeric(10,2),
    status Text,
    created_at  TIMESTAMPTZ NOT NULL,
    updated_at  TIMESTAMPTZ NOT NULL
);