select
    user_id,
    full_name,
    cast(birth_date as date)            as birth_date,
    msisdn,
    lower(email)                        as email,
    city,
    region,
    cast(signup_ts as timestamp)        as signup_ts,
    signup_device_id,
    signup_ip,
    upper(kyc_level)                    as kyc_level
from {{ source('raw', 'users') }}
