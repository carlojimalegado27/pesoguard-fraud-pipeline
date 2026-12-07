-- Cash-ins just under the reporting threshold, counted in rolling 7-day windows.
{% set thr = var('reporting_threshold') %}
with near_threshold as (
    select user_id, txn_id, txn_ts, amount
    from {{ ref('stg_transactions') }}
    where txn_type = 'CASH_IN'
      and amount >= 0.9 * {{ thr }}
      and amount < {{ thr }}
)

select
    a.user_id,
    a.txn_ts                         as window_start_ts,
    count(*)                         as near_threshold_cash_ins_7d,
    sum(b.amount)                    as near_threshold_value_7d
from near_threshold a
join near_threshold b
  on b.user_id = a.user_id
 and b.txn_ts between a.txn_ts and a.txn_ts + interval 7 day
group by 1, 2
