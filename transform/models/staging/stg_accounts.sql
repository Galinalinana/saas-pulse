select
    cast(account_id as int64) as account_id,
    name,
    country,
    cast(created_at as timestamp) as created_at,
    cast(updated_at as timestamp) as updated_at
from {{ source('raw', 'accounts') }}
qualify row_number() over (partition by account_id order by updated_at desc) = 1
