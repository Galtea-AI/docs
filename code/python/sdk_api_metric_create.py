"""
SDK API: Metric Create
Demonstrates how to create metrics for evaluating products.
"""

from datetime import datetime

from galtea import (
    ContentFilterTarget,
    Galtea,
    MetadataCondition,
    MetricApplicabilityRules,
    MonitorMessageCondition,
)

run_identifier = datetime.now().strftime("%Y%m%d%H%M%S")

galtea = Galtea(api_key="YOUR_API_KEY")

# @start ai_evaluation
metric = galtea.metrics_v2.create(
    name="accuracy_v1_" + run_identifier,
    evaluator_model_name="GPT-4.1",
    source="partial_prompt",
    judge_prompt="Determine whether the actual output is equivalent to the expected output",
    evaluation_params=["input", "actual_output", "expected_output"],
    tags=["custom", "accuracy"],
    description="A custom accuracy metric.",
    judge_generation_settings={"temperature": 0.3, "max_output_tokens": 512},
    pass_threshold=0.7,
    applicability_scope="production",
    applicability_threshold=0.3,
)
# @end ai_evaluation

if metric.active_revision_id is None:
    raise ValueError("metric.active_revision_id is None")
revision = galtea.revisions.get(revision_id=metric.active_revision_id)
if revision.applicability_scope != "PRODUCTION" or revision.applicability_threshold != 0.3:
    raise ValueError("the applicability check was not stored")
galtea.metrics_v2.delete(metric_id=metric.id)

# @start applicability_rules
metric = galtea.metrics_v2.create(
    name="premium_tone_" + run_identifier,
    source="self_hosted",
    description="Scores the tone of the agent. It applies only to premium customers.",
    # Apply only to a premium customer who asks for a refund or a cancellation and writes at least two messages.
    applicability_rules=MetricApplicabilityRules(
        scope="all",
        metadata_conditions=[MetadataCondition(key="customer_type", pattern="^premium$")],
        filter_query="refund, cancel",
        filter_target=ContentFilterTarget.INPUT,
        message_conditions=[MonitorMessageCondition(count="user_messages", operator="gte", value=2)],
    ),
)
# @end applicability_rules

if metric.active_revision_id is None:
    raise ValueError("metric.active_revision_id is None")
rules = galtea.revisions.get(revision_id=metric.active_revision_id).applicability_rules
if rules is None or rules.scope != "ALL" or rules.metadata_conditions[0].key != "customer_type":
    raise ValueError("the applicability rules were not stored")
if rules.filter_query != "refund, cancel" or rules.filter_target != "INPUT" or not rules.message_conditions:
    raise ValueError("the word and message rules were not stored")
galtea.metrics_v2.delete(metric_id=metric.id)

# @start self_hosted
metric = galtea.metrics_v2.create(
    name="accuracy_v1_self_" + run_identifier,
    source="self_hosted",
    tags=["custom", "accuracy"],
    description="A custom accuracy metric calculated by our custom score function.",
)
# @end self_hosted

galtea.metrics_v2.delete(metric_id=metric.id)

# Setup: create a user group for the human evaluation example
user_group = galtea.user_groups.create(
    name="qa-team-" + run_identifier,
    description="QA annotators for human evaluation",
)
if user_group is None:
    raise ValueError("user_group is None")
user_group_id = user_group.id

# @start human_evaluation
metric = galtea.metrics_v2.create(
    name="human_eval_v1_" + run_identifier,
    source="human_evaluation",
    judge_prompt="Review the actual output and score it based on helpfulness, accuracy, and tone. Score 1 if the response is helpful and accurate. Score 0 if it is unhelpful or incorrect.",
    evaluation_params=["input", "actual_output", "expected_output"],
    user_group_ids=[user_group_id],
    tags=["human", "quality"],
    description="A human evaluation metric scored by QA annotators.",
)
# @end human_evaluation

galtea.metrics_v2.delete(metric_id=metric.id)
