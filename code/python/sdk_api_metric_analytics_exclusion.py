"""
SDK API: Revision Analytics Exclusion
Demonstrates how to check the impact of excluding a revision from
analytics, then exclude and include it again.
"""

from datetime import datetime

from galtea import Galtea

run_identifier = datetime.now().strftime("%Y%m%d%H%M%S%f")

galtea = Galtea(api_key="YOUR_API_KEY")

metric = galtea.metrics_v2.create(
    name="analytics-exclusion-demo-" + run_identifier,
    source="self_hosted",
    description="Metric for the analytics exclusion documentation demo.",
)
revision_id = metric.active_revision_id
if revision_id is None:
    raise ValueError("the metric has no active revision")

try:
    # @start get_analytics_exclusion_impact
    impact = galtea.revisions.get_analytics_exclusion_impact(revision_id=revision_id)
    print(f"Results affected:  {impact.result_count}")
    for product in impact.products:
        print(f"  {product.name}: {product.result_count} results")
    # @end get_analytics_exclusion_impact

    # @start exclude_from_analytics
    revision = galtea.revisions.exclude_from_analytics(revision_id=revision_id)
    print(f"Excluded from analytics at: {revision.excluded_from_analytics_at}")
    # @end exclude_from_analytics

    # @start include_in_analytics
    revision = galtea.revisions.include_in_analytics(revision_id=revision_id)
    # @end include_in_analytics
finally:
    galtea.metrics_v2.delete(metric_id=metric.id)

assert revision.excluded_from_analytics_at is None
