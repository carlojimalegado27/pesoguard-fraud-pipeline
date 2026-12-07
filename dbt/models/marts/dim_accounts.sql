-- One row per account with profile and activity totals (snapshot view).
with users as (
    select * from {{ ref('stg_users') }}
),

txn as (
    select
        user_id,
        count(*)                                             as txn_count,
        sum(amount) filter (where direction = 'IN')          as total_in,
        sum(amount) filter (where direction = 'OUT')         as total_out,
        max(txn_ts)                                          as last_txn_ts
    from {{ ref('stg_transactions') }}
    group by 1
),

dev as (
    select user_id, count(distinct device_id) as devices_used
    from {{ ref('int_logins_enriched') }}
    group by 1
),

loans as (
    select
        user_id,
        count(*)                                        as loans_taken,
        count(*) filter (where status = 'DEFAULTED')    as loans_defaulted,
        sum(principal)                                  as loan_principal_total
    from {{ ref('int_loan_outcomes') }}
    group by 1
)

select
    u.user_id,
    u.full_name,
    u.msisdn,
    u.email,
    u.city,
    u.region,
    u.kyc_level,
    u.signup_ts,
    date_diff('day', u.signup_ts, timestamp '{{ var("snapshot_ts") }}') as account_age_days,
    u.signup_device_id,
    coalesce(d.devices_used, 1)          as devices_used,
    coalesce(t.txn_count, 0)             as txn_count,
    coalesce(t.total_in, 0)              as total_in,
    coalesce(t.total_out, 0)             as total_out,
    t.last_txn_ts,
    coalesce(l.loans_taken, 0)           as loans_taken,
    coalesce(l.loans_defaulted, 0)       as loans_defaulted,
    coalesce(l.loan_principal_total, 0)  as loan_principal_total,
    r.ring_id,
    r.ring_size
from users u
left join txn t using (user_id)
left join dev d using (user_id)
left join loans l using (user_id)
left join {{ ref('int_account_rings') }} r using (user_id)
