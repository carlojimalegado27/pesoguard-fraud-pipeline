-- SIM swap -> credential/OTP reset within 24h -> outbound money within 24h.
with swaps as (
    select s.sim_event_id, s.event_ts as swap_ts, s.channel, u.user_id
    from {{ ref('stg_sim_events') }} s
    join {{ ref('stg_users') }} u on u.msisdn = s.msisdn
    where s.event_type = 'SIM_SWAP'
),

resets as (
    select user_id, event_ts, event_type, device_id
    from {{ ref('stg_account_events') }}
    where event_type in ('OTP_RESET', 'PASSWORD_RESET', 'PHONE_CHANGE')
),

first_reset as (
    select
        s.*,
        min(r.event_ts) as reset_ts,
        arg_min(r.event_type, r.event_ts) as reset_type,
        arg_min(r.device_id, r.event_ts)  as reset_device_id
    from swaps s
    join resets r
      on r.user_id = s.user_id
     and r.event_ts between s.swap_ts and s.swap_ts + interval 24 hour
    group by all
),

outbound as (
    select user_id, txn_ts, amount
    from {{ ref('stg_transactions') }}
    where direction = 'OUT' and txn_type in ('P2P_SEND', 'CASH_OUT')
)

select
    f.*,
    date_diff('minute', f.swap_ts, f.reset_ts)  as minutes_swap_to_reset,
    coalesce(sum(o.amount), 0)                  as outbound_24h,
    count(o.txn_ts)                             as outbound_txn_count
from first_reset f
left join outbound o
  on o.user_id = f.user_id
 and o.txn_ts between f.reset_ts and f.reset_ts + interval 24 hour
group by all
