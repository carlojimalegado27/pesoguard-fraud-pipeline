-- Every (account, device) and (account, signup IP) link, with how many
-- accounts share that entity and when this account first used it.
with device_links as (
    select user_id, device_id as entity_id, 'DEVICE' as entity_type, min(login_ts) as first_used_ts
    from {{ ref('stg_logins') }}
    where is_success
    group by 1, 2
    union all
    select user_id, signup_device_id, 'DEVICE', signup_ts from {{ ref('stg_users') }}
),

ip_links as (
    select user_id, signup_ip as entity_id, 'SIGNUP_IP' as entity_type, signup_ts as first_used_ts
    from {{ ref('stg_users') }}
),

links as (
    select user_id, entity_id, entity_type, min(first_used_ts) as first_used_ts
    from (select * from device_links union all select * from ip_links)
    group by 1, 2, 3
)

select
    l.user_id,
    l.entity_type,
    l.entity_id,
    l.first_used_ts,
    count(*) over (partition by l.entity_type, l.entity_id) as accounts_sharing,
    coalesce(d.is_emulator, false) as is_emulator
from links l
left join {{ ref('stg_devices') }} d
  on l.entity_type = 'DEVICE' and d.device_id = l.entity_id
