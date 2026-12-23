-- Checks on the source data, based on docs/business_rules.md.
-- Each query lists the rows that break a rule, so the expected result is 0 rows.

-- 1. Duplicate invoices: the same subscription is billed twice for the same period.
SELECT
    subscription_id,
    period_start,
    COUNT(*) AS invoice_count
FROM invoices
GROUP BY subscription_id, period_start
HAVING COUNT(*) > 1;

-- 2. Overlapping subscriptions: a new one starts before the account's previous one has ended.
WITH ordered AS (
    SELECT
        account_id,
        subscription_id,
        started_at,
        LAG(ended_at) OVER account_history AS previous_ended_at,
        ROW_NUMBER() OVER account_history AS row_num
    FROM subscriptions
    WINDOW account_history AS (
        PARTITION BY account_id
        ORDER BY started_at, subscription_id
    )
)
SELECT
    account_id,
    subscription_id,
    started_at,
    previous_ended_at
FROM ordered
WHERE row_num > 1
  AND (previous_ended_at IS NULL OR previous_ended_at > started_at);

-- 3. Service not stopped: an invoice is uncollectible, but its subscription
--    did not end 7 days after the billing date.
SELECT
    i.invoice_id,
    i.subscription_id,
    i.period_start + 7 AS expected_ended_at,
    s.ended_at
FROM invoices i
JOIN subscriptions s ON s.subscription_id = i.subscription_id
WHERE i.status = 'uncollectible'
  AND s.ended_at IS DISTINCT FROM i.period_start + 7;
