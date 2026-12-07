-- How much of each account's incoming P2P money leaves again within 24 hours.
with receives as (
    select txn_id, user_id, txn_ts, amount, counterparty_user_id
    from {{ ref('stg_transactions') }}
    where txn_type = 'P2P_RECEIVE'
),

outs as (
    select user_id, txn_ts, amount
    from {{ ref('stg_transactions') }}
    where direction = 'OUT' and txn_type in ('CASH_OUT', 'P2P_SEND')
),

per_receive as (
    select
        r.txn_id,
        r.user_id,
        r.txn_ts,
        r.amount,
        r.counterparty_user_id,
        least(
            r.amount,
            coalesce((
                select sum(o.amount)
                from outs o
                where o.user_id = r.user_id
                  and o.txn_ts > r.txn_ts
                  and o.txn_ts <= r.txn_ts + interval 24 hour
            ), 0)
        ) as moved_on_24h
    from receives r
),

users as (
    select user_id, signup_ts from {{ ref('stg_users') }}
)

select
    p.user_id,
    count(*)                                        as p2p_received_count,
    count(distinct p.counterparty_user_id)          as distinct_senders,
    sum(p.amount)                                   as p2p_received_value,
    sum(p.moved_on_24h)                             as moved_on_24h_value,
    round(sum(p.moved_on_24h) / nullif(sum(p.amount), 0), 3) as pass_through_ratio,
    min(p.txn_ts)                                   as first_receive_ts,
    date_diff('day', min(u.signup_ts), min(p.txn_ts)) as account_age_days_at_first_receive
from per_receive p
join users u using (user_id)
group by p.user_id
