select
    cast(invoice_id as int64) as invoice_id,
    cast(subscription_id as int64) as subscription_id,
    cast(period_start as date) as period_start,
    cast(period_end as date) as period_end,
    cast(amount as numeric) as amount,
    cast(updated_at as timestamp) as updated_at,
    currency,
    status,
    cast(created_at as timestamp) as created_at
from {{ source('raw', 'invoices') }}
qualify row_number() over (partition by invoice_id order by updated_at desc) = 1
