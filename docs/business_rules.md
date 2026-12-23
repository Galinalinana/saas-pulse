# Business rules

These rules define how the simulated company bills its customers and how MRR is calculated. The data generator follows them, and the dbt models and tests rely on them.

## Out of scope for version 1

Taxes, free plans, trials, discounts, refunds, proration, price changes, and customers who return after canceling. All amounts are in CAD. All dates are in UTC.

## Plans

| Plan | Monthly price | Annual price (10 × monthly) | MRR from an annual subscription |
|---|---|---|---|
| Basic | $29 | $290 | $24.17 |
| Pro | $99 | $990 | $82.50 |
| Business | $299 | $2,990 | $249.17 |

## Subscriptions

1. An account has at most one active subscription at a time.
2. A subscription is active on date `D` when `started_at <= D` and (`ended_at` is null or `D < ended_at`). `ended_at` is the first day **without** service.
3. Upgrades, downgrades, and switches between monthly and annual billing take effect on the next billing date. The old subscription row is ended and a new row is added with `started_at` equal to the old `ended_at`. The change is recorded on the day it takes effect.
4. A cancellation stores two dates: `canceled_at`, when the customer asked to cancel, and `ended_at`, the next billing date, when service stops.
5. Rows are never physically deleted.

## Billing

1. Customers pay in advance. An invoice is issued on the first day of each billing period, for the full price of the plan.
2. The billing day is the day of the month on which the current subscription row started. In shorter months it is the last day of the month.
3. There is one invoice per subscription per billing period.

## Failed payments

1. Payment is attempted on the billing date. If it fails, it is retried 3 days and 7 days after the billing date. Each attempt is one row in `payments`.
2. If any attempt succeeds, the invoice is paid.
3. If all three attempts fail, the invoice is uncollectible and the subscription ends 7 days after the billing date, even if a later cancellation was already scheduled.
4. The subscription stays active, and counts toward MRR, while payment is being retried.

## MRR

Monthly MRR is the sum of the monthly amounts of all subscriptions that are active on the last day of the month. The monthly amount is the plan price for monthly billing, and the annual price divided by 12 for annual billing. Amounts are rounded only in the final result.

### Worked examples

| Customer | Jan 31 | Feb 28 | Mar 31 | Apr 30 |
|---|---|---|---|---|
| A: starts Pro annual on Jan 10 | 82.50 | 82.50 | 82.50 | 82.50 |
| B: starts Pro monthly on Jan 15, asks to downgrade to Basic on Feb 3, asks to cancel on Mar 20 | 99.00 | 29.00 | 29.00 | 0.00 |
| C: starts Basic monthly on Jan 28, all payment attempts fail for the Mar 28 invoice | 29.00 | 29.00 | 29.00 | 0.00 |

- **B:** the downgrade takes effect on Feb 15, and service ends on Apr 15.
- **C:** the subscription ends on Apr 4, so it still counts on Mar 31 even though that invoice is never paid.
