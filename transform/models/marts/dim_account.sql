select
    account_id,
    name as account_name,
    country,
    cast(created_at as date) as signup_date
from {{ ref('stg_accounts') }}
