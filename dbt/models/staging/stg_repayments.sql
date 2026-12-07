select
    repayment_id,
    loan_id,
    cast(repaid_ts as timestamp)        as repaid_ts,
    cast(amount as decimal(14, 2))      as amount
from {{ source('raw', 'repayments') }}
