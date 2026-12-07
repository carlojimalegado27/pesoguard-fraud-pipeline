-- EVALUATION ONLY: compares fired rules against the generator's planted labels.
-- An alert counts as a true positive when the account is involved in any
-- planted fraud (as victim or perpetrator).
with labels as (
    select user_id, any_value(fraud_type) as fraud_type
    from {{ source('ground_truth', 'fraud_labels') }}
    group by 1
),

flagged as (
    select distinct rule_code, rule_name, user_id from {{ ref('fct_alerts') }}
)

select
    f.rule_code,
    any_value(f.rule_name)                                  as rule_name,
    count(*)                                                as accounts_flagged,
    count(l.user_id)                                        as true_positives,
    count(*) - count(l.user_id)                             as false_positives,
    round(count(l.user_id) / count(*), 3)                   as precision
from flagged f
left join labels l using (user_id)
group by 1
order by 1
