select
    cast(subscription_id as int64) as subscription_id,
    cast(account_id as int64) as account_id,
    cast(plan_price_id as int64) as plan_price_id,
    cast(started_at as date) as started_at,
    cast(canceled_at as date) as canceled_at,
    cast(ended_at as date) as ended_at,
    cast(created_at as timestamp) as created_at,
    cast(updated_at as timestamp) as updated_at
from {{ source('raw', 'subscriptions') }}
qualify row_number() over (partition by subscription_id order by updated_at desc) = 1
