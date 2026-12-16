"""
SDK Tutorial: Monitor Real User Traffic via OpenTelemetry
Sets session metadata on a session whose turns arrive as OpenTelemetry spans.

The section uses the tracer of the reader's own exporter setup. Here the spans are kept in
memory and sent as OTLP JSON after the section, because the API route that the mocked stack
exposes reads OTLP JSON only. The live snippet job sets no OTLP endpoint, so it skips this file.
"""

import time
from datetime import datetime

import requests
from galtea import Galtea
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from _test_helpers import create_test_product

run_identifier = datetime.now().strftime("%Y%m%d%H%M%S")

galtea = Galtea(api_key="YOUR_API_KEY")
galtea_api_key = "YOUR_API_KEY"
otlp_traces_endpoint = "YOUR_OTLP_TRACES_ENDPOINT"

product_id = create_test_product(galtea, name="OTel Session Metadata Demo " + run_identifier)
version = galtea.versions.create(product_id=product_id, description="Version the spans route to")
if version is None:
    raise ValueError("version is None")
version_id = version.id
conversation_id = "chat-" + run_identifier

finished_spans = InMemorySpanExporter()
provider = TracerProvider(resource=Resource.create({"galtea.version.id": version_id}))
provider.add_span_processor(SimpleSpanProcessor(finished_spans))

# @start session_metadata_before_spans
# 1. Create the session first, on the Version your spans route to,
#    with your conversation ID as its custom ID and the metadata you want to store.
session = galtea.sessions.create(
    version_id=version_id,
    custom_id=conversation_id,
    is_production=True,
    metadata={"channel": "web", "plan": "pro"},
)

# 2. Emit the spans of the conversation with the same conversation key.
#    `provider` is your TracerProvider, whose exporter sends to Galtea.
#    Galtea adds their turns to the session above and keeps its metadata.
tracer = provider.get_tracer("my-agent")
with tracer.start_as_current_span("chat-turn") as span:
    span.set_attribute("galtea.session.custom_id", conversation_id)
    span.set_attribute("galtea.span.input", "Which plan am I on?")
    span.set_attribute("galtea.span.output", "You are on the Pro plan.")
# @end session_metadata_before_spans

if session is None:
    raise ValueError("session is None")


def otlp_json(spans) -> dict:
    """The finished spans as one OTLP/JSON export request, with string attributes only."""
    return {
        "resourceSpans": [
            {
                "resource": {
                    "attributes": [
                        {"key": k, "value": {"stringValue": str(v)}} for k, v in provider.resource.attributes.items()
                    ]
                },
                "scopeSpans": [
                    {
                        "scope": {"name": "my-agent"},
                        "spans": [
                            {
                                "traceId": format(s.context.trace_id, "032x"),
                                "spanId": format(s.context.span_id, "016x"),
                                "name": s.name,
                                "kind": 1,
                                "startTimeUnixNano": str(s.start_time),
                                "endTimeUnixNano": str(s.end_time),
                                "attributes": [
                                    {"key": k, "value": {"stringValue": str(v)}} for k, v in s.attributes.items()
                                ],
                            }
                            for s in spans
                        ],
                    }
                ],
            }
        ]
    }


assert len(finished_spans.get_finished_spans()) == 1, "The span was not recorded"
response = requests.post(
    otlp_traces_endpoint,
    json=otlp_json(finished_spans.get_finished_spans()),
    headers={"Authorization": f"Bearer {galtea_api_key}"},
    timeout=60,
)
response.raise_for_status()
assert not response.json().get("partialSuccess", {}).get("rejectedSpans"), response.text

for _ in range(60):
    turns = galtea.traces.list(session_id=session.id)
    if turns:
        break
    time.sleep(1)
else:
    raise ValueError("The turn of the spans never reached the session")

sessions_on_version = galtea.sessions.list(version_id=version_id)
assert [s.id for s in sessions_on_version] == [session.id], "The spans opened another session"
assert len(turns) == 1
stored = galtea.sessions.get(session.id)
assert stored.metadata == {"channel": "web", "plan": "pro"}
# The span carries no galtea.session.metadata.<key> attribute, so the session has no span values.
assert not stored.span_metadata, stored.span_metadata

provider.shutdown()

# === Cleanup ===
galtea.products.delete(product_id=product_id)
