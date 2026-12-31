-- One row per day
select
    date_day,
    date_trunc(date_day, month) as month_start,
    date_day = last_day(date_day, month) as is_month_end
from unnest(generate_date_array('2025-12-01', '2027-12-31')) as date_day
