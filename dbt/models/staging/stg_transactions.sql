select
    txn_id,
    transfer_id,
    user_id,
    cast(txn_ts as timestamp)           as txn_ts,
    cast(txn_ts as date)                as txn_date,
    upper(txn_type)                     as txn_type,
    upper(direction)                    as direction,
    cast(amount as decimal(14, 2))      as amount,
    counterparty_user_id,
    channel,
    device_id,
    ip_address
from {{ source('raw', 'transactions') }}
