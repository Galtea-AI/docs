"""
SDK API: Evaluation Create
Demonstrates how to create evaluations for all traces within a session.
"""

from datetime import datetime

from _test_helpers import create_test_product
from galtea import CustomScoreEvaluationMetric, EntityNotFoundException, Galtea

run_identifier = datetime.now().strftime("%Y%m%d%H%M%S")

galtea = Galtea(api_key="YOUR_API_KEY")

# Register a product for this demo
product_id = create_test_product(
    galtea,
    name="Evaluation Create Demo " + run_identifier,
    description="Demo product for evaluation create API",
    capabilities="Demo capabilities",
    inabilities="Demo inabilities",
)

version = galtea.versions.create(
    product_id=product_id,
    description="Demo version for evaluation create",
)
if version is None:
    raise ValueError("version is None")
version_id = version.id


# @start usage_example_using_the_metricinput_1
# First, create a session and log traces
session = galtea.sessions.create(version_id=version_id, is_production=True)
galtea.traces.create_batch(
    session_id=session.id,
    conversation_turns=[
        {"role": "user", "content": "Hi"},
        {"role": "assistant", "content": "Hello!"},
        {"role": "user", "content": "How are you?"},
        {"role": "assistant", "content": "I am fine, thank you."},
    ],
)


# Define scoring logic as a class
class PolitenessCheck(CustomScoreEvaluationMetric):
    def __init__(self):
        super().__init__(name="politeness-check")

    def measure(self, *args, actual_output: str | None = None, **kwargs) -> float:
        if actual_output is None:
            return 0.0
        polite_words = ["please", "thank you", "you're welcome"]
        return 1.0 if any(word in actual_output.lower() for word in polite_words) else 0.0


# Create the metric in the platform if it doesn't exist yet
# @start metrics_v2_create_if_missing
try:
    galtea.metrics_v2.get_by_name(name="politeness-check")
except EntityNotFoundException:
    galtea.metrics_v2.create(
        name="politeness-check",
        source="self_hosted",
        description="Checks if polite words appear in the output",
    )
# @end metrics_v2_create_if_missing

# Now, evaluate the entire session
evaluations = galtea.evaluations.create(
    session_id=session.id,
    metrics=[
        {"name": "Role Adherence"},  # Galtea-hosted metric
        {"name": "Conversation Relevancy"},  # Galtea-hosted metric
        {"score": PolitenessCheck()},  # Self-hosted with dynamic scoring
        # Note: No 'name' or ID key in dict - it comes from PolitenessCheck(name="...")
    ],
)
# @end usage_example_using_the_metricinput_1


# @start parameters
metrics = [
    {"name": "Role Adherence"},  # By name: the metric's active revision
    {"metric_id": "metric_abc123"},  # By metric ID: its active revision
    {"revision_id": "revision_abc123"},  # By revision ID: that revision
    {"name": "my-custom-metric", "score": 0.85},  # Pre-computed score (self-hosted)
    {"score": PolitenessCheck()},  # Dynamic scoring (self-hosted)
]
# @end parameters


# === Cleanup ===
galtea.products.delete(product_id=product_id)
metric = galtea.metrics_v2.get_by_name(name="politeness-check")
galtea.metrics_v2.delete(metric_id=metric.id)
