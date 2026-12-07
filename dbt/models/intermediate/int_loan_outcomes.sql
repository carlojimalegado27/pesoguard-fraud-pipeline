-- Loan status as of the snapshot, repayment behaviour and borrower history.
with loans as (
    select * from {{ ref('stg_loans') }}
),

repaid as (
    select loan_id, sum(amount) as repaid_amount, min(repaid_ts) as first_repaid_ts
    from {{ ref('stg_repayments') }}
    group by 1
),

cash_outs as (
    select user_id, txn_ts, amount
    from {{ ref('stg_transactions') }}
    where txn_type in ('CASH_OUT', 'P2P_SEND')
),

base as (
    select
        l.*,
        coalesce(r.repaid_amount, 0) as repaid_amount,
        r.first_repaid_ts,
        case
            when coalesce(r.repaid_amount, 0) >= l.amount_due then 'PAID'
            when l.due_ts < timestamp '{{ var("snapshot_ts") }}' then 'DEFAULTED'
            else 'ACTIVE'
        end as status
    from loans l
    left join repaid r using (loan_id)
),

with_history as (
    select
        b.*,
        count(*) filter (where b.status = 'PAID') over w_prior   as prior_paid_loans,
        max(b.principal) over w_prior                            as max_prior_principal
    from base b
    window w_prior as (
        partition by b.user_id order by b.disbursed_ts
        rows between unbounded preceding and 1 preceding
    )
)

select
    h.*,
    round(h.principal / nullif(h.max_prior_principal, 0), 2) as principal_multiple,
    (h.status = 'DEFAULTED' and h.repaid_amount = 0)         as is_first_payment_default,
    min(date_diff('minute', h.disbursed_ts, c.txn_ts))       as minutes_to_cash_out
from with_history h
left join cash_outs c
  on c.user_id = h.user_id
 and c.txn_ts between h.disbursed_ts and h.disbursed_ts + interval 24 hour
 and c.amount >= 0.8 * h.principal
group by all
