-- Every (account, device) and (account, signup IP) link, with how many
-- accounts share that entity. Feeds the ring detection model.
with device_links as (
    select distinct user_id, device_id as entity_id, 'DEVICE' as entity_type
    from {{ ref('stg_logins') }}
    where is_success
    union
    select user_id, signup_device_id, 'DEVICE' from {{ ref('stg_users') }}
),

ip_links as (
    select distinct user_id, signup_ip as entity_id, 'SIGNUP_IP' as entity_type
    from {{ ref('stg_users') }}
),

links as (
    select * from device_links
    union all
    select * from ip_links
)

select
    l.user_id,
    l.entity_type,
    l.entity_id,
    count(*) over (partition by l.entity_type, l.entity_id) as accounts_sharing,
    coalesce(d.is_emulator, false) as is_emulator
from links l
left join {{ ref('stg_devices') }} d
  on l.entity_type = 'DEVICE' and d.device_id = l.entity_id
