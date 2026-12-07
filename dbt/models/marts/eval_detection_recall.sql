-- EVALUATION ONLY: share of each planted fraud type caught by any rule.
with labels as (
    select user_id, fraud_type from {{ source('ground_truth', 'fraud_labels') }}
),

flagged as (
    select user_id, risk_score from {{ ref('fct_account_risk') }}
)

select
    l.fraud_type,
    count(*)                                        as planted_accounts,
    count(f.user_id)                                as detected_accounts,
    round(count(f.user_id) / count(*), 3)           as recall,
    round(avg(f.risk_score), 1)                     as avg_risk_score_detected
from labels l
left join flagged f using (user_id)
group by 1
order by recall desc
