select
    cast(plan_price_id as int64) as plan_price_id,
    cast(plan_id as int64) as plan_id,
    cast(interval_months as int64) as interval_months,
    cast(price as numeric) as price,
    cast(created_at as timestamp) as created_at,
    cast(updated_at as timestamp) as updated_at
from {{ source('raw', 'plan_prices') }}
qualify row_number() over (partition by plan_price_id order by updated_at desc) = 1
