from datetime import datetime

from _test_helpers import create_test_product, wait_for_dataset_ready

from galtea import (
    AgentInput,
    AgentResponse,
    Galtea,
    SpanBase,
    SpanType,
    clear_context,
    set_context,
    start_span,
    traced,
)

run_identifier = datetime.now().strftime("%Y%m%d%H%M%S")

# @start galtea_client
galtea = Galtea(api_key="YOUR_API_KEY")
# @end galtea_client


# Always register a fresh product to avoid cross-contamination with other scripts
_demo_product_id = create_test_product(
    galtea,
    name="Financial Assistant " + run_identifier,
    description="A conversational AI assistant designed to provide financial guidance to individuals with limited financial literacy. It empowers users to make informed investment decisions and manage their wealth effectively through accessible, easy-to-understand information.",
    capabilities="* Explain basic investment concepts (e.g., stocks, bonds, mutual funds)\n* Provide information on different types of savings and investment accounts\n* Guide users on creating a simple personal budget\n* Offer general strategies for wealth management\n* Define financial terms and jargon\n",
    inabilities="* Cannot provide personalized investment recommendations or financial advice\n* Does not execute trades or manage user investment portfolios\n* Cannot access user's bank accounts or financial information\n* Does not offer tax advice\n* Cannot assist with loan applications or debt management\n",
)

# @start product_list
products = galtea.products.list(limit=10)
# @end product_list

product_id = _demo_product_id
product_name = [p for p in products if p.id == _demo_product_id][0].name

# @start product_get
product = galtea.products.get(product_id=product_id)
# @end product_get

if product is None:
    raise ValueError("product from get is None")

# @start product_get_by_name
product = galtea.products.get_by_name(name=product_name)
# @end product_get_by_name
if product is None:
    raise ValueError("product from get_by_name is None")

# @start version_create
version = galtea.versions.create(
    product_id=product_id,
    description="Demo version created via SDK",
)
# @end version_create
if version is None:
    raise ValueError("version from create is None")

version_id = version.id

# @start version_create_from_parent
child_version_name = "Version-docs-child-" + run_identifier

child_version = galtea.versions.create(
    name=child_version_name,
    product_id=product_id,
    description="Iteration of the previous version",
    parent_version_id=version_id,
)
# @end version_create_from_parent
if child_version is None:
    raise ValueError("child_version from create is None")

# @start version_list
versions = galtea.versions.list(product_id=product_id, limit=5)
# @end version_list
if versions is None or len(versions) == 0:
    raise ValueError("versions from list is None or empty")

# @start version_list_by_parent
child_versions = galtea.versions.list(product_id=product_id, parent_version_id=version_id)
# @end version_list_by_parent
if child_versions is None:
    raise ValueError("child_versions from list is None")

# @start version_get
version = galtea.versions.get(version_id=version_id)
# @end version_get
if version is None:
    raise ValueError("version from get is None")

# @start version_get_by_name
version = galtea.versions.get_by_name(product_id=product_id, version_name=child_version_name)
# @end version_get_by_name
if version is None:
    raise ValueError("version from get_by_name is None")

# @start version_update
updated_version = galtea.versions.update(
    version_id=version_id,
    description="Iteration with a larger context window",
    facts={"model": "gpt-4o", "temperature": "0.7"},
)
# @end version_update
if updated_version.facts != {"model": "gpt-4o", "temperature": "0.7"}:
    raise ValueError("version from update does not hold the facts that were sent")

# @start version_get_or_create
nightly_facts = {"model": "gpt-4o-mini", "prompt_version": "12"}

nightly_version = galtea.versions.get_or_create(
    product_id=product_id,
    facts=nightly_facts,
    name="Nightly build " + run_identifier,
    auto_detect_commit_hash=True,
)

# The same facts always answer the same version, so a second job reuses the first one.
same_version = galtea.versions.get_or_create(
    product_id=product_id,
    facts=nightly_facts,
    auto_detect_commit_hash=True,
)
# @end version_get_or_create
if nightly_version.id != same_version.id:
    raise ValueError("get_or_create answered two versions for one state")

dataset_name = "accuracy-test-docs-" + run_identifier

# @start test_create
dataset = galtea.datasets.create(
    name=dataset_name,
    type="ACCURACY",
    product_id=product_id,
    ground_truth_file_path="path/to/knowledge.md",
    language="english",
    max_test_cases=5,
)
# @end test_create
if dataset is None:
    raise ValueError("dataset from create is None")

dataset_id = dataset.id

# @start test_list
datasets = galtea.datasets.list(product_id=product_id, limit=10)
# @end test_list
if datasets is None or len(datasets) == 0:
    raise ValueError("datasets from list is None or empty")

# @start test_get
dataset = galtea.datasets.get(dataset_id=dataset_id)
# @end test_get
if dataset is None:
    raise ValueError("dataset from get is None")

# @start test_get_by_name
dataset = galtea.datasets.get_by_name(product_id=product_id, dataset_name=dataset_name)
# @end test_get_by_name
if dataset is None:
    raise ValueError("dataset from get_by_name is None")


# @start test_case_create
test_case = galtea.test_cases.create(
    dataset_id=dataset_id,
    input="What is the capital of France?",
    expected_output="Paris",
    context="Geography facts",
    variant="original",
)
# @end test_case_create
if test_case is None:
    raise ValueError("test_case from create is None")

test_case_id = test_case.id

# @start test_case_list
test_cases = galtea.test_cases.list(dataset_id=dataset_id, limit=20)
# @end test_case_list
if test_cases is None or len(test_cases) == 0:
    raise ValueError("test_cases from list is None or empty")

# @start test_case_get
test_case = galtea.test_cases.get(test_case_id=test_case_id)
# @end test_case_get
if test_case is None:
    raise ValueError("test_case from get is None")

metric_name = "metric-docs-" + run_identifier

# @start metric_create
metric = galtea.metrics_v2.create(
    name=metric_name,
    evaluator_model_name="GPT-4.1",
    source="partial_prompt",
    judge_prompt="Evaluate if the actual_output is polite.",
    evaluation_params=["input", "actual_output"],
    description="Checks politeness",
)
# @end metric_create
if metric.active_revision_id is None:
    raise ValueError("metric from create has no active revision")

metric_name = metric.name
metric_id = metric.id
metric_revision_id = metric.active_revision_id

# @start metric_list
metrics = galtea.metrics_v2.list(limit=20)
# @end metric_list
if metrics is None or len(metrics) == 0:
    raise ValueError("metrics from list is None or empty")

# @start metric_get
metric = galtea.metrics_v2.get(metric_id=metric_id)
# @end metric_get
if metric is None:
    raise ValueError("metric from get is None")

# @start metric_get_by_name
metric = galtea.metrics_v2.get_by_name(name=metric_name)
# @end metric_get_by_name
if metric is None:
    raise ValueError("metric from get_by_name is None")

# === Metrics and revisions as separate objects ===
metric_v2_name = "metric-v2-docs-" + run_identifier

# @start metrics_v2_create
metric_v2 = galtea.metrics_v2.create(
    name=metric_v2_name,
    source="partial_prompt",
    evaluator_model_name="GPT-4.1",
    judge_prompt="Evaluate if the actual_output is polite.",
    evaluation_params=["input", "actual_output"],
    description="Checks politeness",
    tags=["docs"],
)
# @end metrics_v2_create
assert metric_v2.active_revision_id is not None

# @start metrics_v2_get
metric_v2 = galtea.metrics_v2.get(metric_id=metric_v2.id)
# @end metrics_v2_get
assert metric_v2.name == metric_v2_name

# @start metrics_v2_get_by_name
metric_v2 = galtea.metrics_v2.get_by_name(name=metric_v2_name)
# @end metrics_v2_get_by_name
assert metric_v2.description == "Checks politeness"

# @start metrics_v2_list
metrics_v2 = galtea.metrics_v2.list(tags=["docs"], limit=20)
# @end metrics_v2_list
assert metric_v2.id in [m.id for m in metrics_v2]

# @start metrics_v2_update
metric_v2 = galtea.metrics_v2.update(metric_id=metric_v2.id, description="Checks how polite the answer is")
# @end metrics_v2_update
assert metric_v2.description == "Checks how polite the answer is"

# @start revisions_create
revision = galtea.revisions.create(
    metric_id=metric_v2.id,
    name="formal",
    evaluator_model_name="GPT-4.1",
    judge_prompt="Evaluate if the actual_output is polite and formal.",
    evaluation_params=["input", "actual_output"],
)
# @end revisions_create
assert revision.name == "formal"
assert galtea.metrics_v2.get(metric_id=metric_v2.id).active_revision_id == revision.id

# @start revisions_list
revisions = galtea.revisions.list(metric_id=metric_v2.id)
# @end revisions_list
assert len(revisions) == 2

# @start revisions_get
revision = galtea.revisions.get(revision_id=revision.id)
# @end revisions_get
assert revision.metric_id == metric_v2.id

# @start metrics_v2_delete
galtea.metrics_v2.delete(metric_id=metric_v2.id)
# @end metrics_v2_delete


# This file keeps the manual session / trace / evaluation calls on purpose: it is the
# per-method reference the SDK API pages embed, so each call has to appear on its own. Product code
# should prefer `galtea.evaluations.run()`, which does the whole loop in one call.

# @start session_create
session = galtea.sessions.create(version_id=version_id, test_case_id=test_case_id, is_production=False)
# @end session_create
if session is None:
    raise ValueError("session from create is None")

session_id = session.id
custom_session_id = "custom-session-" + run_identifier

# @start session_get_or_create
session = galtea.sessions.get_or_create(
    custom_id=custom_session_id,
    version_id=version_id,
    test_case_id=test_case_id,
    metadata={"authenticated_user_id": "user-123"},
)
# @end session_get_or_create
if session is None:
    raise ValueError("session from get_or_create is None")

# @start session_list
sessions = galtea.sessions.list(version_id=version_id, limit=10)
# @end session_list
if sessions is None or len(sessions) == 0:
    raise ValueError("sessions from list is None or empty")

# @start session_get
session = galtea.sessions.get(session_id=session_id)
# @end session_get
if session is None:
    raise ValueError("session from get is None")

# @start session_get_by_custom_id
session_by_custom = galtea.sessions.get_by_custom_id(custom_id=custom_session_id, version_id=version_id)
# @end session_get_by_custom_id
if session_by_custom is None:
    raise ValueError("session from get_by_custom_id is None")

# @start session_update
updated_session = galtea.sessions.update(
    session_id=session_id,
    custom_id=custom_session_id + "_" + run_identifier,
    metadata={"updated_at": run_identifier},
)
# @end session_update
if updated_session is None:
    raise ValueError("session from update is None")

# @start trace_create
trace = galtea.traces.create(
    session_id=session_id,
    input="What is the capital of France?",
    output="Paris",
    latency=150.5,
)
# @end trace_create
if trace is None:
    raise ValueError("trace from create is None")

trace_id = trace.id

# @start trace_create_batch
trace = galtea.traces.create_batch(
    session_id=session_id,
    conversation_turns=[
        {"role": "user", "content": "Hi"},
        {"role": "assistant", "content": "Hello!"},
    ],
)
# @end trace_create_batch
if trace is None or len(trace) == 0:
    raise ValueError("traces from create_batch is None or empty")

# @start trace_update
trace = galtea.traces.update(
    trace_id=trace_id,
    output="Paris is the capital.",
    cost=0.0001,
)
# @end trace_update
if trace is None:
    raise ValueError("trace from update is None")

# @start trace_list
trace = galtea.traces.list(session_id=session_id)
# @end trace_list
if trace is None or len(trace) == 0:
    raise ValueError("traces from list is None or empty")

# @start trace_get
trace = galtea.traces.get(trace_id=trace_id)
# @end trace_get
if trace is None:
    raise ValueError("trace from get is None")


# @start trace_create_and_evaluate_basic
# Create trace and evaluate in a single call
trace, evaluations = galtea.traces.create_and_evaluate(
    session_id=session_id,
    input="What is the capital of France?",
    output="The capital of France is Paris.",
    metrics=[{"name": "Factual Accuracy"}, {"name": "Answer Relevancy"}],
)
# @end trace_create_and_evaluate_basic
if trace is None:
    raise ValueError("trace from create_and_evaluate is None")
if evaluations is None or len(evaluations) == 0:
    raise ValueError("evaluations from create_and_evaluate is None or empty")


# Create a specification and link a metric so we can evaluate by specification_ids
specification = galtea.specifications.create(
    product_id=product_id,
    name="Accurate and relevant answers",
    description="The assistant must provide accurate and relevant answers to user questions.",
    type="POLICY",
    dataset_type="BEHAVIOR",
)
galtea.specifications.link_metrics(
    specification_id=specification.id,
    metric_ids=[metric_revision_id],
)

# @start trace_create_and_evaluate_specification_ids
# Evaluate using metrics linked to specifications (no need to list metrics manually)
trace, evaluations = galtea.traces.create_and_evaluate(
    session_id=session_id,
    input="What is the capital of France?",
    output="The capital of France is Paris.",
    specification_ids=[specification.id],
)
# @end trace_create_and_evaluate_specification_ids
if trace is None:
    raise ValueError("trace from create_and_evaluate with spec_ids is None")
if evaluations is None or len(evaluations) == 0:
    raise ValueError("evaluations from create_and_evaluate with spec_ids is None or empty")


# @start trace_generate
# Define your agent function
def my_agent(user_message: str) -> str:
    return f"Response to: {user_message}"


trace = galtea.traces.generate(agent=my_agent, session=session, input="Generate something")
# @end trace_generate
if trace is None:
    raise ValueError("trace from generate is None")


# @start span_decorator
@traced(type=SpanType.TOOL, name="calculate_sum")
def calculate(a, b):
    return a + b


def my_maths_agent(input_data: AgentInput) -> AgentResponse:
    message = input_data.last_user_message_str() or ""
    a, b = map(int, message.split(","))
    return AgentResponse(content=f"Result: {calculate(a, b)}")


trace = galtea.traces.generate(
    agent=my_maths_agent,
    session=session,
    input="5,3",
)
# @end span_decorator

# @start span_set_context
span_context = set_context(trace_id=trace_id)
# @end span_set_context

# @start span_clear_context
clear_context(span_context)
# @end span_clear_context

# @start span_start_span
with start_span("manual_span", type="SPAN") as span:
    # Do work
    span.update(metadata={"status": "done"})
# @end span_start_span


# @start span_create
manual_span = galtea.spans.create(
    trace_id=trace_id,
    name="manual_db_call",
    type=SpanType.TOOL,
    start_time="2023-01-01T12:00:00Z",
    end_time="2023-01-01T12:00:01Z",
)
# @end span_create

span_id = manual_span.id if manual_span else "YOUR_SPAN_ID"

# @start span_create_batch
galtea.spans.create_batch(
    [
        SpanBase(
            trace_id=trace_id,
            name="batch_span_1",
            type=SpanType.SPAN,
        )
    ]
)
# @end span_create_batch

# @start span_list
spans = galtea.spans.list(trace_id=trace_id)
# @end span_list
if spans is None or len(spans) == 0:
    raise ValueError("spans from list is None or empty")

span_id = spans[0].id
if span_id is None:
    raise ValueError("span_id is None")

# @start span_get
span = galtea.spans.get(span_id=span_id)
# @end span_get
if span is None:
    raise ValueError("span from get is None")

behavior_dataset = galtea.datasets.create(
    product_id=product_id,
    name="behavior-test-from-file-docs-" + run_identifier,
    type="BEHAVIOR",
    dataset_file_path="path/to/behavior_dataset.csv",
)

security_dataset = galtea.datasets.create(
    product_id=product_id,
    name="security-test-from-file-docs-" + run_identifier,
    type="SECURITY",
    dataset_file_path="path/to/security_dataset.csv",
)

accuracy_dataset = galtea.datasets.create(
    product_id=product_id,
    name="accuracy-test-from-file-docs-" + run_identifier,
    type="ACCURACY",
    dataset_file_path="path/to/accuracy_dataset.csv",
)

behavior_test_case = galtea.test_cases.list(dataset_id=behavior_dataset.id, limit=1)[0]

behavior_session = galtea.sessions.create(
    version_id=version_id,
    is_production=False,
    test_case_id=behavior_test_case.id,
)


# @start simulator_simulate
# Define your agent function
def my_agent(user_message: str) -> str:
    return f"Response to: {user_message}"


simulation_result = galtea.simulator.simulate(
    session_id=behavior_session.id,
    agent=my_agent,
    max_turns=3,
)
# @end simulator_simulate
if simulation_result is None:
    raise ValueError("simulation_result from simulate is None")

# @start evaluation_create_single_turn
evaluations = galtea.evaluations.create_single_turn(
    version_id=version_id,
    test_case_id=test_case_id,
    actual_output="Paris",
    metrics=[{"name": "Factual Accuracy"}],
)
# @end evaluation_create_single_turn
if evaluations is None or len(evaluations) == 0:
    raise ValueError("evaluations from create_single_turn is None or empty")

self_hosted_metric_name = "self-hosted-metric-docs"
try:
    self_hosted_metric = galtea.metrics_v2.get_by_name(name=self_hosted_metric_name)
except Exception:
    self_hosted_metric = None
if self_hosted_metric is not None:
    galtea.metrics_v2.delete(metric_id=self_hosted_metric.id)
self_hosted_metric = galtea.metrics_v2.create(
    name=self_hosted_metric_name,
    source="self_hosted",
    description="A self-hosted metric for demonstration",
)

# @start evaluation_create_single_turn_self_hosted
evaluations = galtea.evaluations.create_single_turn(
    version_id=version_id,
    test_case_id=test_case_id,
    actual_output="Paris",
    metrics=[{"name": self_hosted_metric.name, "score": 0.75}],
)
# @end evaluation_create_single_turn_self_hosted
if evaluations is None or len(evaluations) == 0:
    raise ValueError("evaluations from create_single_turn is None or empty")

# @start trace_create_and_evaluate_precomputed
# With pre-computed scores for self-hosted metrics
trace, evaluations = galtea.traces.create_and_evaluate(
    session_id=session_id,
    output="Model response...",
    metrics=[
        {"name": "Factual Accuracy"},
        {"name": self_hosted_metric.name, "score": 0.95},  # Pre-computed score
    ],
)
# @end trace_create_and_evaluate_precomputed
if trace is None or evaluations is None:
    raise ValueError("trace or evaluations from create_and_evaluate is None")

# @start trace_create_and_evaluate_custom
# With dynamic score calculation using CustomScoreEvaluationMetric
from galtea import CustomScoreEvaluationMetric


class MyMetric(CustomScoreEvaluationMetric):
    def measure(self, *args, actual_output: str | None = None, **kwargs) -> float:
        # Your custom scoring logic
        return 0.95


custom_metric = MyMetric(name=self_hosted_metric.name)

trace, evaluations = galtea.traces.create_and_evaluate(
    session_id=session_id,
    output="Model response...",
    metrics=[
        {"name": "Factual Accuracy"},
        {"score": custom_metric},  # Dynamic score calculation
    ],
)
# @end trace_create_and_evaluate_custom
if trace is None or evaluations is None:
    raise ValueError("trace or evaluations from create_and_evaluate is None")

# @start evaluation_create_single_turn_production
evaluations = galtea.evaluations.create_single_turn(
    version_id=version_id,
    is_production=True,
    input="What is the capital of France?",
    actual_output="Paris",
    metrics=[{"name": "Answer Relevancy"}],
)
# @end evaluation_create_single_turn_production

# @start evaluation_create
evaluations = galtea.evaluations.create(
    session_id=session_id,
    metrics=[{"name": "Role Adherence"}, {"name": "Conversation Relevancy"}],
)
# @end evaluation_create
if evaluations is None or len(evaluations) == 0:
    raise ValueError("evaluations from create is None or empty")

# @start evaluation_create_with_specification_ids
# Resolve metrics automatically from linked specifications instead of listing them
evaluations = galtea.evaluations.create(
    session_id=session_id,
    specification_ids=[specification.id],
)
# @end evaluation_create_with_specification_ids
if evaluations is None or len(evaluations) == 0:
    raise ValueError("evaluations from create with specification_ids is None or empty")

# @start evaluation_create_self_hosted
evaluations = galtea.evaluations.create(
    session_id=session_id,
    metrics=[{"name": self_hosted_metric.name, "score": 0.85}],
)
# @end evaluation_create_self_hosted
if evaluations is None or len(evaluations) == 0:
    raise ValueError("evaluations from create is None or empty")

# @start evaluation_create_from_trace
# Evaluate a specific trace by providing its ID
evaluations = galtea.evaluations.create(
    trace_id=trace_id,
    metrics=[{"name": "Factual Accuracy"}, {"name": "Answer Relevancy"}],
)
# @end evaluation_create_from_trace
if evaluations is None or len(evaluations) == 0:
    raise ValueError("evaluations from create with trace_id is None or empty")

# @start evaluation_create_from_trace_with_specification_ids
# Evaluate the trace by resolving metrics from linked specifications
evaluations = galtea.evaluations.create(
    trace_id=trace_id,
    specification_ids=[specification.id],
)
# @end evaluation_create_from_trace_with_specification_ids
if evaluations is None or len(evaluations) == 0:
    raise ValueError("evaluations from create with trace_id + specification_ids is None or empty")

# @start evaluation_create_production
production_session = galtea.sessions.create(version_id=version_id, is_production=True)

# Create a trace for the production session first
production_trace = galtea.traces.create(
    session_id=production_session.id,
    input="Production user query",
    output="Production response",
)

evaluations = galtea.evaluations.create(
    session_id=production_session.id,
    metrics=[{"name": self_hosted_metric.name, "score": 0.85}],
)
# @end evaluation_create_production
if evaluations is None or len(evaluations) == 0:
    raise ValueError("evaluations from create is None or empty")

# @start evaluation_create_production_with_specification_ids
# Create a production session and a trace, then evaluate it by
# resolving metrics from linked specifications (no need to list metrics)
production_session = galtea.sessions.create(version_id=version_id, is_production=True)

galtea.traces.create(
    session_id=production_session.id,
    input="Production user query",
    output="Production response",
)

evaluations = galtea.evaluations.create(
    session_id=production_session.id,
    specification_ids=[specification.id],
)
# @end evaluation_create_production_with_specification_ids
if evaluations is None or len(evaluations) == 0:
    raise ValueError("evaluations from production create with specification_ids is None or empty")

# @start evaluation_list
evaluations = galtea.evaluations.list(session_id=session_id)
# @end evaluation_list
if evaluations is None or len(evaluations) == 0:
    raise ValueError("evaluations_list from list is None or empty")

evaluation_id = evaluations[0].id

# @start evaluation_retry
retry_result = galtea.evaluations.retry(id=evaluation_id)
print(f"Retried: {retry_result['retried']}, Skipped: {retry_result['skipped']}")
# @end evaluation_retry

# @start evaluation_display_results
print(f"Total evaluations: {len(evaluations)}")
scores = [ev.score for ev in evaluations if ev.score is not None]
if len(scores) > 0:
    average_score = sum(scores) / len(scores)
    print(f"Average Score: {average_score}")
else:
    print("No scores available yet")

print("Detailed Results:")
for evaluation in evaluations:
    revision = galtea.revisions.get(revision_id=evaluation.revision_id)
    print(f"Metric revision: {revision}")
    print(f"    Score: {evaluation.score}")
    print(f"    Reason: {evaluation.reason}")
# @end evaluation_display_results

# @start evaluation_get
evaluation = galtea.evaluations.get(evaluation_id=evaluation_id)
# @end evaluation_get
if evaluation is None:
    raise ValueError("evaluation from get is None")


# Check if test has finished generating before downloading, if not, await

dataset = wait_for_dataset_ready(galtea, dataset.id)

# @start test_download
downloaded_path = galtea.datasets.download(dataset=dataset, output_directory="./.temp")
# @end test_download

# =============================================================================
# CLEANUP RESOURCES in reverse order
# =============================================================================

# @start evaluation_delete
galtea.evaluations.delete(evaluation_id=evaluation_id)
# @end evaluation_delete

# @start span_delete
galtea.spans.delete(span_id=span_id)
# @end span_delete

# @start trace_delete
galtea.traces.delete(trace_id=trace_id)
# @end trace_delete

# @start session_delete
galtea.sessions.delete(session_id=session_id)
# @end session_delete

# @start version_delete
galtea.versions.delete(version_id=version_id)
# @end version_delete

# @start test_case_delete
galtea.test_cases.delete(test_case_id=test_case_id)
# @end test_case_delete

# @start test_delete
galtea.datasets.delete(dataset_id=dataset_id)
# @end test_delete

# Deleting the product ensures complete cleanup of all associated resources
# @start product_delete
galtea.products.delete(product_id=product_id)
# @end product_delete

# Since metrics are organization-level, we delete the created metric as well
# @start metric_delete
galtea.metrics.delete(metric_id=metric_id)
# @end metric_delete

# === Ensure no Leftovers ===
galtea.metrics_v2.delete(metric_id=self_hosted_metric.id)
