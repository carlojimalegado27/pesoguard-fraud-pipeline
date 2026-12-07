-- One row per fired rule per account. Every rule is explainable: the
-- evidence column states exactly what was observed.
{% set thr = var('reporting_threshold') %}

with r01_ato as (
    select
        user_id,
        'R01' as rule_code,
        event_ts as alert_ts,
        outbound_3h as amount_at_risk,
        format('Login from a new device, {} within {} min of it, then ₱{:,.0f} sent out within 3h to {}',
               replace(lower(replace(event_type, '_', ' ')), 'otp', 'OTP'), greatest(abs(minutes_login_to_change), 1),
               outbound_3h::double,
               distinct_payees_3h || case when distinct_payees_3h = 1 then ' payee' else ' payees' end) as evidence
    from {{ ref('int_takeover_sequences') }}
    where outbound_3h >= 5000
),

r02_sim as (
    select
        user_id,
        'R02',
        swap_ts,
        outbound_24h,
        format('SIM swap via {}, {} {} min later, then ₱{:,.0f} sent out within 24h',
               lower(replace(channel, '_', ' ')), replace(lower(replace(reset_type, '_', ' ')), 'otp', 'OTP'),
               minutes_swap_to_reset, outbound_24h::double)
    from {{ ref('int_sim_swap_sequences') }}
    where outbound_24h >= 5000
),

r03_mule as (
    select
        user_id,
        'R03',
        first_receive_ts,
        moved_on_24h_value,
        format('Received ₱{:,.0f} from {} senders; {:.0f}% moved on within 24h',
               p2p_received_value::double, distinct_senders, pass_through_ratio * 100)
    from {{ ref('int_account_flows') }}
    where distinct_senders >= 3
      and pass_through_ratio >= 0.8
      and p2p_received_value >= 10000
),

r04_ring as (
    -- Dated when the account made its most recent shared link (for a
    -- takeover victim that is the attacker's login), and never before the
    -- start of the observed period.
    select
        r.user_id,
        'R04',
        greatest(
            max(e.first_used_ts),
            (select min(txn_ts) from {{ ref('stg_transactions') }})
        ),
        cast(0 as decimal(14, 2)),
        format('Member of {} ({} accounts, {}{})',
               any_value(r.ring_id), any_value(r.ring_size),
               any_value(r.shared_devices) || case when any_value(r.shared_devices) = 1 then ' shared phone' else ' shared phones' end,
               case when bool_or(r.uses_emulator) then ', emulator detected' else '' end)
    from {{ ref('int_account_rings') }} r
    join {{ ref('int_shared_entities') }} e
      on e.user_id = r.user_id
     and e.accounts_sharing >= 2
     and not (e.entity_type = 'SIGNUP_IP' and e.accounts_sharing > {{ var('shared_ip_max_accounts') }})
    where r.ring_size >= 4 or r.uses_emulator
    group by r.user_id
),

r05_fpd as (
    select
        user_id,
        'R05',
        due_ts,
        principal,
        format('First loan {} (₱{:,.0f}) never repaid; 80%+ cashed out {} min after disbursal',
               loan_id, principal::double, minutes_to_cash_out)
    from {{ ref('int_loan_outcomes') }}
    where is_first_payment_default
      and minutes_to_cash_out <= 360
      and prior_paid_loans = 0
),

r06_bust as (
    select
        user_id,
        'R06',
        disbursed_ts,
        principal,
        format('{} loans repaid, then a ₱{:,.0f} loan ({:.1f}x the previous largest) defaulted with no payment',
               prior_paid_loans, principal::double, principal_multiple::double)
    from {{ ref('int_loan_outcomes') }}
    where status = 'DEFAULTED'
      and repaid_amount = 0
      and prior_paid_loans >= 2
      and principal_multiple >= 2.5
),

r07_struct as (
    select
        user_id,
        'R07',
        min(window_start_ts),
        max(near_threshold_value_7d),
        format('{} cash-ins between ₱{:,.0f} and ₱{:,.0f} within 7 days',
               max(near_threshold_cash_ins_7d), (0.9 * {{ thr }})::double, ({{ thr }})::double)
    from {{ ref('int_structuring_windows') }}
    where near_threshold_cash_ins_7d >= 3
    group by user_id
),

unioned as (
    select * from r01_ato
    union all select * from r02_sim
    union all select * from r03_mule
    union all select * from r04_ring
    union all select * from r05_fpd
    union all select * from r06_bust
    union all select * from r07_struct
)

select
    md5(u.user_id || u.rule_code || cast(u.alert_ts as varchar)) as alert_id,
    u.user_id,
    u.rule_code,
    c.rule_name,
    c.fraud_family,
    c.severity,
    c.weight,
    u.alert_ts,
    cast(u.alert_ts as date) as alert_date,
    cast(u.amount_at_risk as decimal(14, 2)) as amount_at_risk,
    u.evidence
from unioned u
join {{ ref('rule_catalog') }} c using (rule_code)
