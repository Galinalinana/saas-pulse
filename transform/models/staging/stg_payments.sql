select
    cast(payment_id as int64) as payment_id,
    cast(invoice_id as int64) as invoice_id,
    cast(attempt_number as int64) as attempt_number,
    cast(amount as numeric) as amount,
    status,
    cast(attempted_at as date) as attempted_at,
    cast(updated_at as timestamp) as updated_at,
    cast(created_at as timestamp) as created_at
from {{ source('raw', 'payments') }}
qualify row_number() over (partition by payment_id order by updated_at desc) = 1
