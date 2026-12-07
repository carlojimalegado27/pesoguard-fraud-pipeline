-- Daily platform activity and alert volume.
with days as (
    select cast(d as date) as activity_date
    from range(
        (select min(txn_date) from {{ ref('stg_transactions') }}),
        (select max(txn_date) from {{ ref('stg_transactions') }}) + interval 1 day,
        interval 1 day
    ) t(d)
),

txn as (
    select
        txn_date                                                 as activity_date,
        count(*)                                                 as txn_count,
        sum(amount) filter (where direction = 'OUT')             as outflow_value,
        count(distinct user_id)                                  as active_accounts
    from {{ ref('stg_transactions') }}
    group by 1
),

signups as (
    select cast(signup_ts as date) as activity_date, count(*) as new_accounts
    from {{ ref('stg_users') }}
    group by 1
),

alerts as (
    select
        alert_date                                            as activity_date,
        count(*)                                              as alerts,
        count(*) filter (where severity = 'Critical')         as critical_alerts,
        sum(amount_at_risk)                                   as amount_at_risk
    from {{ ref('fct_alerts') }}
    group by 1
)

select
    d.activity_date,
    coalesce(t.txn_count, 0)        as txn_count,
    coalesce(t.outflow_value, 0)    as outflow_value,
    coalesce(t.active_accounts, 0)  as active_accounts,
    coalesce(s.new_accounts, 0)     as new_accounts,
    coalesce(a.alerts, 0)           as alerts,
    coalesce(a.critical_alerts, 0)  as critical_alerts,
    coalesce(a.amount_at_risk, 0)   as amount_at_risk
from days d
left join txn t using (activity_date)
left join signups s using (activity_date)
left join alerts a using (activity_date)
order by 1
