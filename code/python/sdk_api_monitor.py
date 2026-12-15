"""
SDK API: Monitor
Demonstrates how to create, list, get, update, pause, resume, and delete monitors.
"""

from datetime import datetime

from galtea import Galtea, MetadataCondition, MetadataConditionSource, MonitorMessageCondition

from _test_helpers import create_test_product

run_identifier = datetime.now().strftime("%Y%m%d%H%M%S%f")

galtea = Galtea(api_key="YOUR_API_KEY")

product_id: str = create_test_product(
    galtea,
    name=f"docs-monitor-product-{run_identifier}",
    description="Product for monitor documentation",
    capabilities="Answer questions about products",
    inabilities="Cannot process payments",
)

# A monitor scores production sessions with metrics, not specific metric revisions.
# Pass the metric's id, `metric.metric_id`, not the revision id `metric.id`.
# A monitor cannot bind a self-hosted metric: it evaluates production sessions with no caller
# to supply a score, and a self-hosted metric's score always comes from the caller.
metric = galtea.metrics.create(
    name=f"monitor-demo-metric-{run_identifier}",
    evaluator_model_name="GPT-4.1",
    source="partial_prompt",
    judge_prompt="Determine whether the actual output answers the input politely and on topic",
    evaluation_params=["input", "actual_output"],
    description="Metric for monitor documentation",
)
if metric is None:
    raise ValueError("metric is None")
if metric.metric_id is None:
    raise ValueError("metric.metric_id is None")
metric_id: str = metric.metric_id

# @start create
monitor = galtea.monitors.create(
    name="Production quality monitor",
    product_id=product_id,
    metric_ids=[metric_id],
    # Optional: watch a single version. Omit to watch every version of the product.
    # version_id="your-version-id",
    sampling_percentage=10,  # score 10% of production sessions (default)
    monthly_credit_cap=5000,  # stop scoring after 5000 credits this month; None means uncapped
    message_conditions=[
        MonitorMessageCondition(count="messages", operator="gt", value=1)
    ],  # the default: skip a session where only the agent spoke once
)
# @end create

if monitor is None:
    raise ValueError("monitor is None")

# A Specification groups the metrics that measure one product requirement. A monitor can bind it
# instead of picking metrics, and follows the Specification's metric links from its next scan.
specification = galtea.specifications.create(
    product_id=product_id,
    name="Answer product questions",
    description="The assistant answers questions about the product politely and on topic.",
    type="CAPABILITY",
)
if specification is None:
    raise ValueError("specification is None")
galtea.specifications.link_metrics(specification_id=specification.id, metric_ids=[metric.id])

# @start create_with_specification
specification_monitor = galtea.monitors.create(
    name="Production specification monitor",
    product_id=product_id,
    specification_ids=[specification.id],
    # Optional: add metrics too. The monitor scores the union of both.
    # metric_ids=[metric_id],
)
# @end create_with_specification

if specification_monitor is None:
    raise ValueError("specification_monitor is None")

# @start create_with_metadata_conditions
premium_monitor = galtea.monitors.create(
    name="Premium customers monitor",
    product_id=product_id,
    metric_ids=[metric_id],
    # Score only sessions whose metadata says customer_type "premium" and a region that starts with "eu-",
    # served by a version whose facts say model "gpt-4o".
    metadata_conditions=[
        MetadataCondition(key="customer_type", pattern="^premium$"),
        MetadataCondition(key="region", pattern="^eu-"),
        MetadataCondition(source=MetadataConditionSource.VERSION_FACTS, key="model", pattern="^gpt-4o$"),
    ],
)
# @end create_with_metadata_conditions

if premium_monitor is None:
    raise ValueError("premium_monitor is None")
assert [(condition.source, condition.key, condition.pattern) for condition in premium_monitor.metadata_conditions] == [
    ("session_metadata", "customer_type", "^premium$"),
    ("session_metadata", "region", "^eu-"),
    ("version_facts", "model", "^gpt-4o$"),
]

# @start get
monitor = galtea.monitors.get(monitor_id=monitor.id)
# @end get

# @start list
monitors = galtea.monitors.list(
    product_ids=[product_id],
    statuses=["ACTIVE"],
)
# @end list

# @start update
# Raise the sampling rate. Only the fields you pass change.
galtea.monitors.update(monitor.id, sampling_percentage=25)
# @end update

# @start update_message_conditions
# Turn the message filter off, so every session is eligible whatever its number of messages.
galtea.monitors.update(monitor.id, message_conditions=[])
# @end update_message_conditions

# @start update_metadata_conditions
# Turn the metadata filter off, so a session is eligible whatever its metadata.
galtea.monitors.update(premium_monitor.id, metadata_conditions=[])
# @end update_metadata_conditions

# @start update_specifications
# Replace the bound Specifications. Pass an empty list to unbind them all.
# The monitor must keep at least one metric or Specification.
galtea.monitors.update(specification_monitor.id, specification_ids=[specification.id])
# @end update_specifications

# @start pause
# Stop scoring until the monitor is resumed. The monitor keeps its configuration.
paused_monitor = galtea.monitors.pause(monitor.id)
# @end pause

# @start resume
# Score new production sessions again.
resumed_monitor = galtea.monitors.resume(monitor.id)
# @end resume

# @start delete
galtea.monitors.delete(monitor_id=monitor.id)
# @end delete

galtea.monitors.delete(monitor_id=specification_monitor.id)
galtea.monitors.delete(monitor_id=premium_monitor.id)
