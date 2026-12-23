# Source database ERD

The source database has six tables. Every table also has `created_at` and `updated_at` timestamps, which are left out of the diagram.

```mermaid
erDiagram
    accounts ||--o{ subscriptions : "has"
    plans ||--|{ plan_prices : "is sold at"
    plan_prices ||--o{ subscriptions : "is chosen by"
    subscriptions ||--|{ invoices : "is billed by"
    invoices ||--|{ payments : "is paid through"

    accounts {
        integer account_id PK
        text name
        text country
    }
    plans {
        integer plan_id PK
        text name
    }
    plan_prices {
        integer plan_price_id PK
        integer plan_id FK
        integer interval_months "1 = monthly, 12 = annual"
        numeric price
    }
    subscriptions {
        integer subscription_id PK
        integer account_id FK
        integer plan_price_id FK
        date started_at
        date canceled_at "null unless the customer asked to cancel"
        date ended_at "first day without service, null if ongoing"
    }
    invoices {
        integer invoice_id PK
        integer subscription_id FK
        date period_start
        date period_end "first day of the next period"
        numeric amount
        text currency
        text status "open, paid, uncollectible"
    }
    payments {
        integer payment_id PK
        integer invoice_id FK
        integer attempt_number "1 to 3"
        date attempted_at
        numeric amount
        text status "succeeded, failed"
    }
```

## Design decisions

- **Plans and prices are separate tables.** A plan has one price per billing interval, so the plan name is stored once and a new interval is a new row. A subscription points to a price, which identifies both the plan and the billing interval.
- **The interval is stored as a number of months.** The monthly amount for MRR is `price / interval_months`, with no special case for annual billing.
- **Only primary keys and timestamps are enforced by the database.** Foreign keys and required fields are deliberately not enforced, so that bad records can reach the pipeline and be caught by its tests.
