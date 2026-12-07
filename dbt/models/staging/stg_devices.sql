select
    device_id,
    device_model,
    os,
    cast(first_seen_ts as timestamp)    as first_seen_ts,
    coalesce(is_emulator, false)        as is_emulator
from {{ source('raw', 'devices') }}
