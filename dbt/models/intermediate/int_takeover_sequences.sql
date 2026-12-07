-- Credential change shortly after a login from a never-seen device,
-- with the money that left the account in the following 3 hours.
with events as (
    select * from {{ ref('stg_account_events') }}
),

new_device_logins as (
    select * from {{ ref('int_logins_enriched') }} where is_new_device
),

outbound as (
    select user_id, txn_ts, amount, counterparty_user_id
    from {{ ref('stg_transactions') }}
    where direction = 'OUT' and txn_type in ('P2P_SEND', 'CASH_OUT')
),

paired as (
    select
        e.event_id,
        e.user_id,
        e.event_ts,
        e.event_type,
        e.device_id,
        max(l.login_ts)                 as new_device_login_ts,
        max(l.failed_logins_prior_1h)   as failed_logins_prior_1h
    from events e
    join new_device_logins l
      on l.user_id = e.user_id
     and l.device_id = e.device_id
     and l.login_ts between e.event_ts - interval 60 minute and e.event_ts + interval 5 minute
    group by 1, 2, 3, 4, 5
)

select
    p.*,
    date_diff('minute', p.new_device_login_ts, p.event_ts)      as minutes_login_to_change,
    coalesce(sum(o.amount), 0)                                  as outbound_3h,
    count(o.txn_ts)                                             as outbound_txn_count,
    count(distinct o.counterparty_user_id)                      as distinct_payees_3h,
    min(o.txn_ts)                                               as first_outbound_ts
from paired p
left join outbound o
  on o.user_id = p.user_id
 and o.txn_ts between p.event_ts and p.event_ts + interval 3 hour
group by all
