select
    loan_id,
    user_id,
    cast(disbursed_ts as timestamp)     as disbursed_ts,
    cast(principal as decimal(14, 2))   as principal,
    cast(fee as decimal(14, 2))         as fee,
    cast(principal + fee as decimal(14, 2)) as amount_due,
    term_days,
    cast(due_ts as timestamp)           as due_ts
from {{ source('raw', 'loans') }}
