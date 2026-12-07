-- Successful logins with "is this a device/IP the account has used before?"
with logins as (
    select * from {{ ref('stg_logins') }}
),

users as (
    select user_id, signup_device_id, signup_ip from {{ ref('stg_users') }}
),

first_use as (
    select user_id, device_id, min(login_ts) as first_login_ts
    from logins
    where is_success
    group by 1, 2
),

failed as (
    select user_id, login_ts from logins where not is_success
)

select
    l.login_id,
    l.user_id,
    l.login_ts,
    l.device_id,
    l.ip_address,
    (l.device_id <> u.signup_device_id and l.login_ts = f.first_login_ts) as is_new_device,
    (
        select count(*)
        from failed x
        where x.user_id = l.user_id
          and x.login_ts between l.login_ts - interval 1 hour and l.login_ts
    ) as failed_logins_prior_1h
from logins l
join users u using (user_id)
join first_use f
  on f.user_id = l.user_id and f.device_id = l.device_id
where l.is_success
