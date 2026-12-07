select
    sim_event_id,
    msisdn,
    cast(event_ts as timestamp)         as event_ts,
    upper(event_type)                   as event_type,
    channel
from {{ source('raw', 'sim_events') }}
