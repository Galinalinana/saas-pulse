select
    price.plan_price_id,
    price.plan_id,
    plan.name as plan_name,
    price.interval_months,
    case price.interval_months
        when 1 then 'monthly'
        when 12 then 'annual'
    end as billing_interval,
    price.price,
    (price.price / price.interval_months) as monthly_amount
from {{ ref('stg_plan_prices') }} as price
left join {{ ref('stg_plans') }} as plan
on plan.plan_id = price.plan_id
