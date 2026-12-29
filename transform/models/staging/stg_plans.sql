select
    cast(plan_id as int64) as plan_id,
    name,
    cast(created_at as timestamp) as created_at,
    cast(updated_at as timestamp) as updated_at
from {{ source('raw', 'plans') }}
qualify row_number() over (partition by plan_id order by updated_at desc) = 1
