-- One row per month end
select
    dates.date_day as month_end,
    count(subscriptions.subscription_id) as active_subscriptions,
    round(sum(subscriptions.monthly_amount), 2) as mrr
from {{ ref('dim_date') }} as dates
left join {{ ref('fact_subscriptions') }} as subscriptions
    on subscriptions.started_at <= dates.date_day
    and (subscriptions.ended_at is null or dates.date_day < subscriptions.ended_at)
where dates.is_month_end
    and dates.date_day <= (select cast(max(updated_at) as date) from {{ ref('stg_invoices') }})
group by dates.date_day
