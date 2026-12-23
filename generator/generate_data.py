"""Generate simulated billing data and write it to the source Postgres database.

The business rules are described in docs/business_rules.md.
"""

import argparse
import os
import random
from datetime import date, datetime, time, timedelta, timezone

import psycopg
from dotenv import load_dotenv
from faker import Faker

# (plan_id, name)
PLANS = [
    (1, "Basic"),
    (2, "Pro"),
    (3, "Business"),
]

# (plan_price_id, plan_id, interval_months, price)
PLAN_PRICES = [
    (1, 1, 1, 29),
    (2, 1, 12, 290),
    (3, 2, 1, 99),
    (4, 2, 12, 990),
    (5, 3, 1, 299),
    (6, 3, 12, 2990),
]

# How likely a new customer is to choose each row of PLAN_PRICES
PLAN_PRICE_WEIGHTS = [35, 10, 30, 10, 10, 5]

# Chance that a customer switches to another price on a billing date
PLAN_CHANGE_RATE = 0.04

# Chance per day that a customer asks to cancel (about 3% per month)
CANCEL_RATE = 0.001

# (days after the billing date, chance that the payment fails)
PAYMENT_ATTEMPTS = [(0, 0.06), (3, 0.50), (7, 0.50)]


def connect():
    """Open a connection to Postgres using the settings in .env."""
    load_dotenv()
    return psycopg.connect(
        host="127.0.0.1",
        port=5432,
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        dbname=os.environ["POSTGRES_DB"],
    )


def at(day, hour):
    """Return a UTC timestamp for the given hour of the day."""
    return datetime.combine(day, time(hour), tzinfo=timezone.utc)


def seed_plans(conn, start_date):
    """Insert the plans and their prices. Rows that already exist are skipped."""
    created_at = at(start_date, 0)
    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO plans (plan_id, name, created_at, updated_at)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (plan_id) DO NOTHING
            """,
            [(*plan, created_at, created_at) for plan in PLANS],
        )
        cur.executemany(
            """
            INSERT INTO plan_prices
                (plan_price_id, plan_id, interval_months, price, created_at, updated_at)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (plan_price_id) DO NOTHING
            """,
            [(*plan_price, created_at, created_at) for plan_price in PLAN_PRICES],
        )


def last_simulated_day(conn):
    """Return the latest day in the database, or None if it has no customers yet.

    Every simulated day adds at least one account, so the newest account marks the last day.
    """
    query = "SELECT (MAX(created_at) AT TIME ZONE 'UTC')::date FROM accounts"
    return conn.execute(query).fetchone()[0]


def add_customers(cur, day, average, rng, fake):
    """Add the day's new accounts, each with its first subscription."""
    last_account_id = cur.execute(
        "SELECT COALESCE(MAX(account_id), 0) FROM accounts"
    ).fetchone()[0]
    last_subscription_id = cur.execute(
        "SELECT COALESCE(MAX(subscription_id), 0) FROM subscriptions"
    ).fetchone()[0]

    for i in range(1, rng.randint(1, 2 * average - 1) + 1):
        # Customers sign up in the first half of the day, before billing runs at 12:00
        signed_up_at = at(day, 0) + timedelta(seconds=rng.randrange(12 * 60 * 60))
        country = rng.choices(["CA", "US"], weights=[70, 30])[0]
        plan_price_id = rng.choices(
            [plan_price[0] for plan_price in PLAN_PRICES], weights=PLAN_PRICE_WEIGHTS
        )[0]

        cur.execute(
            """
            INSERT INTO accounts (account_id, name, country, created_at, updated_at)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (last_account_id + i, fake.company(), country, signed_up_at, signed_up_at),
        )
        cur.execute(
            """
            INSERT INTO subscriptions
                (subscription_id, account_id, plan_price_id, started_at, created_at, updated_at)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                last_subscription_id + i,
                last_account_id + i,
                plan_price_id,
                day,
                signed_up_at,
                signed_up_at,
            ),
        )


def change_plans(cur, day, rng):
    """Move a few customers whose billing date is today to another plan or interval."""
    renewing = cur.execute(
        """
        SELECT s.subscription_id, s.account_id, s.plan_price_id
        FROM subscriptions s
        JOIN invoices i ON i.subscription_id = s.subscription_id
        WHERE s.ended_at IS NULL
        GROUP BY s.subscription_id
        HAVING MAX(i.period_end) = %s
        ORDER BY s.subscription_id
        """,
        (day,),
    ).fetchall()
    new_subscription_id = cur.execute(
        "SELECT COALESCE(MAX(subscription_id), 0) FROM subscriptions"
    ).fetchone()[0]
    changed_at = at(day, 12)

    for subscription_id, account_id, old_price_id in renewing:
        if rng.random() >= PLAN_CHANGE_RATE:
            continue
        new_price_id = rng.choice(
            [plan_price[0] for plan_price in PLAN_PRICES if plan_price[0] != old_price_id]
        )
        new_subscription_id += 1

        # Keep the history: end the old row and add a new one
        cur.execute(
            "UPDATE subscriptions SET ended_at = %s, updated_at = %s WHERE subscription_id = %s",
            (day, changed_at, subscription_id),
        )
        cur.execute(
            """
            INSERT INTO subscriptions
                (subscription_id, account_id, plan_price_id, started_at, created_at, updated_at)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (new_subscription_id, account_id, new_price_id, day, changed_at, changed_at),
        )


def issue_invoices(cur, day):
    """Issue an invoice for every active subscription whose billing date is today."""
    cur.execute(
        """
        WITH billed AS (
            SELECT
                subscription_id,
                COUNT(DISTINCT period_start) AS periods,
                MAX(period_end) AS next_billing_date
            FROM invoices
            GROUP BY subscription_id
        )
        INSERT INTO invoices
            (invoice_id, subscription_id, period_start, period_end,
             amount, currency, status, created_at, updated_at)
        SELECT
            (SELECT COALESCE(MAX(invoice_id), 0) FROM invoices)
                + ROW_NUMBER() OVER (ORDER BY s.subscription_id),
            s.subscription_id,
            %(day)s,
            -- Count months from started_at, so Jan 31 gives Feb 28 and then Mar 31
            (s.started_at + make_interval(
                months => (COALESCE(b.periods, 0)::int + 1) * pp.interval_months
            ))::date,
            pp.price,
            'CAD',
            'open',
            %(billed_at)s,
            %(billed_at)s
        FROM subscriptions s
        JOIN plan_prices pp ON pp.plan_price_id = s.plan_price_id
        LEFT JOIN billed b ON b.subscription_id = s.subscription_id
        WHERE (s.ended_at IS NULL OR %(day)s < s.ended_at)
          AND COALESCE(b.next_billing_date, s.started_at) = %(day)s
        """,
        {"day": day, "billed_at": at(day, 12)},
    )


def collect_payments(cur, day, rng):
    """Try to collect every open invoice that has a payment attempt due today."""
    payment_id = cur.execute(
        "SELECT COALESCE(MAX(payment_id), 0) FROM payments"
    ).fetchone()[0]

    for attempt_number, (days_after, failure_rate) in enumerate(PAYMENT_ATTEMPTS, start=1):
        due = cur.execute(
            """
            SELECT invoice_id, subscription_id, amount
            FROM invoices
            WHERE status = 'open' AND period_start = %s
            ORDER BY invoice_id
            """,
            (day - timedelta(days=days_after),),
        ).fetchall()

        for invoice_id, subscription_id, amount in due:
            # Payments run in the hour after invoices are issued
            paid_at = at(day, 12) + timedelta(seconds=rng.randrange(1, 60 * 60))
            failed = rng.random() < failure_rate
            payment_id += 1
            cur.execute(
                """
                INSERT INTO payments
                    (payment_id, invoice_id, attempt_number, attempted_at,
                     amount, status, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    payment_id,
                    invoice_id,
                    attempt_number,
                    day,
                    amount,
                    "failed" if failed else "succeeded",
                    paid_at,
                    paid_at,
                ),
            )

            if failed and attempt_number < len(PAYMENT_ATTEMPTS):
                continue  # The invoice stays open until the next attempt

            cur.execute(
                "UPDATE invoices SET status = %s, updated_at = %s WHERE invoice_id = %s",
                ("uncollectible" if failed else "paid", paid_at, invoice_id),
            )
            if failed:
                # The last attempt failed: end service today, even if a cancellation is scheduled
                cur.execute(
                    """
                    UPDATE subscriptions SET ended_at = %s, updated_at = %s
                    WHERE subscription_id = %s
                    """,
                    (day, paid_at, subscription_id),
                )


def request_cancellations(cur, day, rng):
    """Let a few customers ask to cancel. Service continues until their next billing date."""
    active = cur.execute(
        """
        SELECT s.subscription_id, MAX(i.period_end) AS next_billing_date
        FROM subscriptions s
        JOIN invoices i ON i.subscription_id = s.subscription_id
        WHERE s.ended_at IS NULL
        GROUP BY s.subscription_id
        ORDER BY s.subscription_id
        """
    ).fetchall()

    for subscription_id, next_billing_date in active:
        if rng.random() >= CANCEL_RATE:
            continue
        # Requests arrive in the afternoon, after payments have run
        requested_at = at(day, 13) + timedelta(seconds=rng.randrange(11 * 60 * 60))
        cur.execute(
            """
            UPDATE subscriptions SET canceled_at = %s, ended_at = %s, updated_at = %s
            WHERE subscription_id = %s
            """,
            (day, next_billing_date, requested_at, subscription_id),
        )


def simulate_day(conn, day, average, seed, fake):
    """Simulate one day of business and commit it as a single transaction."""
    # Seeding by day gives the same data whether days run together or one at a time
    rng = random.Random(f"{seed}-{day}")
    fake.seed_instance(rng.getrandbits(32))

    with conn.cursor() as cur:
        add_customers(cur, day, average, rng, fake)
        # Before invoicing, so that customers who switch are billed at the new price
        change_plans(cur, day, rng)
        issue_invoices(cur, day)
        collect_payments(cur, day, rng)
        request_cancellations(cur, day, rng)
    conn.commit()


def parse_args():
    parser = argparse.ArgumentParser(description="Generate simulated billing data.")
    parser.add_argument("--start", type=date.fromisoformat, required=True,
                        help="first day to simulate (YYYY-MM-DD)")
    parser.add_argument("--end", type=date.fromisoformat,
                        help="last day to simulate; defaults to --start")
    parser.add_argument("--new-accounts", type=int, default=3,
                        help="average number of new accounts per day (default: 3)")
    parser.add_argument("--seed", type=int, default=42,
                        help="the same seed always gives the same data (default: 42)")
    args = parser.parse_args()
    args.end = args.end or args.start
    if args.end < args.start:
        parser.error("--end must not be before --start")
    if args.new_accounts < 1:
        parser.error("--new-accounts must be at least 1")
    return args


def main():
    args = parse_args()
    fake = Faker("en_CA")

    with connect() as conn:
        seed_plans(conn, args.start)

        day = args.start
        last_day = last_simulated_day(conn)
        if last_day is not None:
            next_day = last_day + timedelta(days=1)
            if args.start > next_day:
                raise SystemExit(f"Days must not be skipped. The next day is {next_day}.")
            if args.start < next_day:
                print(f"Skipping days up to {last_day}: already simulated.")
                day = next_day

        simulated = 0
        while day <= args.end:
            simulate_day(conn, day, args.new_accounts, args.seed, fake)
            day += timedelta(days=1)
            simulated += 1

    print(f"Simulated {simulated} day(s).")


if __name__ == "__main__":
    main()
