select
    login_id,
    user_id,
    cast(login_ts as timestamp)         as login_ts,
    device_id,
    ip_address,
    success                             as is_success
from {{ source('raw', 'logins') }}
