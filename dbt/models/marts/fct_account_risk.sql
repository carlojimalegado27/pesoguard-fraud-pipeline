-- Account-level risk score (0-100) built from the rules that fired.
-- Score = 100 * (1 - product(1 - weight/100)): each extra rule adds risk,
-- but the score can never pass 100.
with alerts as (
    select * from {{ ref('fct_alerts') }}
),

per_rule as (
    select
        user_id,
        rule_code,
        any_value(rule_name)  as rule_name,
        any_value(weight)     as weight,
        any_value(severity)   as severity,
        min(alert_ts)         as first_ts,
        sum(amount_at_risk)   as amount_at_risk
    from alerts
    group by 1, 2
),

scored as (
    select
        user_id,
        round(100 * (1 - exp(sum(ln(1 - weight / 100.0)))), 1)  as risk_score,
        count(*)                                                 as rules_fired,
        string_agg(rule_code, ', ' order by weight desc)         as rule_codes,
        arg_max(rule_name, weight)                               as top_reason,
        min(first_ts)                                            as first_alert_ts,
        sum(amount_at_risk)                                      as amount_at_risk
    from per_rule
    group by 1
)

select
    s.user_id,
    a.full_name,
    a.kyc_level,
    a.city,
    a.account_age_days,
    s.risk_score,
    case
        when s.risk_score >= 75 then 'Critical'
        when s.risk_score >= 50 then 'High'
        when s.risk_score >= 30 then 'Medium'
        else 'Low'
    end                     as risk_band,
    s.rules_fired,
    s.rule_codes,
    s.top_reason,
    s.first_alert_ts,
    s.amount_at_risk,
    a.ring_id,
    a.ring_size
from scored s
join {{ ref('dim_accounts') }} a using (user_id)
