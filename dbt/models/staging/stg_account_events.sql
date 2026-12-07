select
    event_id,
    user_id,
    cast(event_ts as timestamp)         as event_ts,
    upper(event_type)                   as event_type,
    device_id,
    ip_address
from {{ source('raw', 'account_events') }}
