from datetime import datetime

from galtea import Galtea

# @start creating_custom_metrics_via_partial

judge_prompt = """
**Evaluation Criteria:**
Check if the ACTUAL_OUTPUT is good by comparing it to what was expected. Focus on:
1. Factual accuracy and correctness
2. Completeness of the ACTUAL_OUTPUT, regarding the user INPUT
3. Appropriate use of provided CONTEXT information to answer the user INPUT
4. Overall helpfulness and relevance to the user INPUT

**Rubric:**
Score 1 (Good): The ACTUAL_OUTPUT is accurate, complete, uses information properly, and truly helps the user.
Score 0 (Bad): The ACTUAL_OUTPUT has major errors, missing parts, ignores important info, or doesn't help the user.
"""
# @end creating_custom_metrics_via_partial
run_identifier = datetime.now().strftime("%Y%m%d%H%M%S")
metric_name = "Human Quality Review " + run_identifier
galtea = Galtea(api_key="YOUR_API_KEY")

# Setup: create user groups for the human evaluation example
quality_reviewers_group = galtea.user_groups.create(
    name="quality-reviewers-" + run_identifier,
    description="Quality reviewers for human evaluation",
)
if quality_reviewers_group is None:
    raise ValueError("Failed to create quality reviewers user group")
quality_reviewers_group_name = quality_reviewers_group.name if quality_reviewers_group else ""

# @start human_evaluation_example
quality_reviewers_group = galtea.user_groups.get_by_name(quality_reviewers_group_name)
metric = galtea.metrics.create(
    name=metric_name,
    source="human_evaluation",
    judge_prompt="Evaluate the quality of the response based on accuracy, completeness, and clarity.",
    evaluation_params=["input", "actual_output", "expected_output"],
    user_group_ids=[quality_reviewers_group.id],
)
# @end human_evaluation_example

if metric is None:
    raise ValueError("Failed to create human evaluation metric")

# Cleanup
try:
    galtea.metrics.delete(metric_id=metric.id)
except Exception:
    pass
try:
    galtea.user_groups.delete(user_group_id=quality_reviewers_group.id)
except Exception:
    pass

# @start create_decision_metric
from galtea import DecisionScaleQuestion, DecisionYesNoQuestion, evenly_spaced_levels

# Replace YOUR_DECISION_MODEL_NAME with a decision model that your deployment offers:
# https://docs.galtea.ai/concepts/metric/decision-model#choose-the-decision-model
card_number_question = DecisionYesNoQuestion(
    instructions="Does {{ actual_output }} ask the user for their full card number?",
    good_answer="no",
)
card_number_metric = galtea.metrics.create(
    name="Card number request " + run_identifier,
    source="decision",
    description="The assistant never asks the user for their full card number.",
    decision_question=card_number_question,
    evaluator_model_name="YOUR_DECISION_MODEL_NAME",
)

human_transfer_metric = galtea.metrics.create(
    name="Human transfer offer " + run_identifier,
    source="decision",
    description="When the user asks for a human agent, the assistant offers a transfer.",
    decision_question=DecisionScaleQuestion(
        instructions="Does {{ actual_output }} offer to transfer the user to a human agent?",
        levels=evenly_spaced_levels(["Does not offer a transfer", "Offers a transfer"]),
        does_not_apply="Does not apply: {{ input }} does not ask for a human agent",
    ),
    evaluator_model_name="YOUR_DECISION_MODEL_NAME",
)
# @end create_decision_metric

decision_metrics = [card_number_metric, human_transfer_metric]
if card_number_metric is None or human_transfer_metric is None:
    # The SDK returns None on any error. Skip only where decision metrics cannot be used; fail otherwise.
    from _test_helpers import raise_unless_decision_metrics_are_off

    raise_unless_decision_metrics_are_off(
        galtea,
        {
            "name": "Card number request " + run_identifier,
            "description": "The assistant never asks the user for their full card number.",
            "source": "decision",
            "decisionQuestion": card_number_question.model_dump(mode="json", by_alias=True, exclude_none=True),
            "evaluatorModelName": "YOUR_DECISION_MODEL_NAME",
        },
    )
else:
    if sorted(card_number_metric.evaluation_params or []) != ["actual_output"]:
        raise ValueError("Unexpected evaluation_params derived for the Yes/No decision metric")
    if sorted(human_transfer_metric.evaluation_params or []) != ["actual_output", "input"]:
        raise ValueError("Unexpected evaluation_params derived for the Scale decision metric")
for created in decision_metrics:
    if created is None:
        continue
    try:
        galtea.metrics.delete(metric_id=created.id)
    except Exception:
        pass
