-- MRR calculated from invoices must equal mrr_monthly. Expected result: 0 rows.
with invoice_mrr as (
    select
        dates.date_day as month_end,
        round(sum(invoices.amount / plans.interval_months), 2) as mrr
    from {{ ref('dim_date') }} as dates
    inner join {{ ref('fact_invoices') }} as invoices
        on invoices.period_start <= dates.date_day
        and dates.date_day < invoices.period_end
    left join {{ ref('dim_plan') }} as plans
        on invoices.plan_price_id = plans.plan_price_id
    where dates.is_month_end
        and not (
            invoices.status = 'uncollectible'
            and dates.date_day >= date_add(invoices.period_start, interval 7 day)
        )
    group by dates.date_day
)

select
    mrr_monthly.month_end,
    mrr_monthly.mrr,
    invoice_mrr.mrr as invoice_mrr
from {{ ref('mrr_monthly') }} as mrr_monthly
left join invoice_mrr
    on mrr_monthly.month_end = invoice_mrr.month_end
where mrr_monthly.mrr is distinct from invoice_mrr.mrr