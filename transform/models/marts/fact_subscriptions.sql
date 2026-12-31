select
    subscriptions.subscription_id,
    subscriptions.account_id,
    subscriptions.plan_price_id,
    subscriptions.started_at,
    subscriptions.canceled_at,
    subscriptions.ended_at,
    plans.monthly_amount
from {{ ref('stg_subscriptions') }} as subscriptions
left join {{ ref('dim_plan') }} as plans
    on subscriptions.plan_price_id = plans.plan_price_id
