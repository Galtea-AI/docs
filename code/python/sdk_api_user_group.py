"""
SDK API: User Group
Demonstrates how to create, list, get, update, delete user groups, and link/unlink users, metrics and products.
"""

from datetime import datetime

from _test_helpers import create_test_product, list_users
from galtea import Galtea, UserGroupPermissionPreset

run_identifier = datetime.now().strftime("%Y%m%d%H%M%S%f")

galtea = Galtea(api_key="YOUR_API_KEY")

# Setup: create two self-hosted metrics for link/unlink demos
metric_1 = galtea.metrics_v2.create(
    name="ug-demo-metric-1-" + run_identifier,
    source="self_hosted",
    description="Temporary metric for user group demo",
)
if metric_1.active_revision_id is None:
    raise ValueError("metric_1 has no active revision")
metric_id_1 = metric_1.active_revision_id

metric_2 = galtea.metrics_v2.create(
    name="ug-demo-metric-2-" + run_identifier,
    source="self_hosted",
    description="Temporary metric for user group demo",
)
if metric_2.active_revision_id is None:
    raise ValueError("metric_2 has no active revision")
metric_id_2 = metric_2.active_revision_id

# @start create
user_group = galtea.user_groups.create(
    name="quality-reviewers-" + run_identifier,
    description="Team responsible for reviewing output quality",
)
# @end create

if user_group is None:
    raise ValueError("user_group is None")

user_group_id = user_group.id

# Setup: fetch a real user ID for link/unlink demos (filtered by organization)
users_data = list_users(galtea, organization_id=user_group.organization_id)
user_id_1 = users_data[0]["id"]

# Setup: create two products for link/unlink demos
product_id_1 = create_test_product(galtea, name="ug-demo-product-1-" + run_identifier)
product_id_2 = create_test_product(galtea, name="ug-demo-product-2-" + run_identifier)

# @start list
user_groups = galtea.user_groups.list(
    sort_by_created_at="desc",
    limit=10,
)
# @end list

# @start get
user_group = galtea.user_groups.get(user_group_id=user_group_id)
# @end get

# @start get_by_name
user_group = galtea.user_groups.get_by_name(name="quality-reviewers-" + run_identifier)
# @end get_by_name

# @start update
user_group = galtea.user_groups.update(
    user_group_id=user_group_id,
    name="senior-quality-reviewers-" + run_identifier,
    description="Senior team for quality reviews",
)
# @end update

# @start update_permissions
# Give the group a permission list: its members can do exactly these actions on the group's
# products, and with metrics, models and comments across the organization, as far as their role allows.
user_group = galtea.user_groups.update(
    user_group_id=user_group_id,
    permissions=["product.read", "analytics.read", "analytics.readCoverage", "metric.read"],
)
# @end update_permissions
assert user_group.permissions == ["analytics.read", "analytics.readCoverage", "metric.read", "product.read"]
assert user_group.permission_preset is None

# @start remove_permissions
# None removes the custom list: the group follows the EDITOR preset.
# Leaving `permissions` out keeps the current list.
user_group = galtea.user_groups.update(user_group_id=user_group_id, permissions=None)
# @end remove_permissions
assert user_group.permissions is None
assert user_group.permission_preset == UserGroupPermissionPreset.EDITOR

# @start update_permission_preset
# The group follows the READER preset. When Galtea changes the preset, the group changes with it.
# Do not send a `permissions` list together with a preset: the API answers 400.
user_group = galtea.user_groups.update(
    user_group_id=user_group_id,
    permission_preset=UserGroupPermissionPreset.READER,
)
# @end update_permission_preset
assert user_group.permission_preset == UserGroupPermissionPreset.READER

# @start link_users
galtea.user_groups.link_users(
    user_group_id=user_group_id,
    user_ids=[user_id_1],
)
# @end link_users

# @start unlink_users
galtea.user_groups.unlink_users(
    user_group_id=user_group_id,
    user_ids=[user_id_1],
)
# @end unlink_users

# @start link_metrics
galtea.user_groups.link_metrics(
    user_group_id=user_group_id,
    metric_ids=[metric_id_1, metric_id_2],
)
# @end link_metrics

# @start create_human_evaluation_metric
metric = galtea.metrics_v2.create(
    name="domain-expert-review-" + run_identifier,
    source="human_evaluation",
    judge_prompt="Review the assistant's response for accuracy and helpfulness. Score 1 if the response is correct and useful, 0 if it contains errors or is unhelpful.",
    evaluation_params=["input", "actual_output", "expected_output"],
    user_group_ids=[user_group_id],
    description="Domain expert review of response quality",
)

# Link the metric to the user group
galtea.user_groups.link_metrics(
    user_group_id=user_group_id,
    metric_ids=[metric.active_revision_id],
)
# @end create_human_evaluation_metric

# @start unlink_metrics
galtea.user_groups.unlink_metrics(
    user_group_id=user_group_id,
    metric_ids=[metric_id_2],
)
# @end unlink_metrics

# @start link_products
galtea.user_groups.link_products(
    user_group_id=user_group_id,
    product_ids=[product_id_1, product_id_2],
)
# @end link_products

# @start unlink_products
galtea.user_groups.unlink_products(
    user_group_id=user_group_id,
    product_ids=[product_id_2],
)
# @end unlink_products

# Cleanup: unlink remaining product before deleting
galtea.user_groups.unlink_products(
    user_group_id=user_group_id,
    product_ids=[product_id_1],
)

# Cleanup: unlink remaining metric before deleting
galtea.user_groups.unlink_metrics(
    user_group_id=user_group_id,
    metric_ids=[metric_id_1],
)

# Cleanup: delete human evaluation metric before deleting user group
# (user group can't be deleted while it's the only group on a metric)
galtea.metrics_v2.delete(metric_id=metric.id)

# @start delete
galtea.user_groups.delete(user_group_id=user_group_id)
# @end delete

# Cleanup: delete the temporary metrics
galtea.metrics_v2.delete(metric_id=metric_1.id)
galtea.metrics_v2.delete(metric_id=metric_2.id)
