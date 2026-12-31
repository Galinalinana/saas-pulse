with payments as (
    select
        invoice_id,
        count(*) as payment_attempts,
        max(case when status = 'succeeded' then attempted_at end) as paid_at
    from {{ ref('stg_payments') }}
    group by invoice_id
)

select
    invoices.invoice_id,
    invoices.subscription_id,
    invoices.period_start,
    invoices.period_end,
    invoices.amount,
    invoices.status,
    invoices.currency,
    subscriptions.account_id,
    subscriptions.plan_price_id,
    payments.paid_at,
    payments.payment_attempts
from {{ ref('stg_invoices') }} as invoices
left join {{ ref('stg_subscriptions') }} as subscriptions
    on invoices.subscription_id = subscriptions.subscription_id
left join payments
    on invoices.invoice_id = payments.invoice_id
