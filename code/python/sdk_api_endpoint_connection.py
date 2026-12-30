"""
SDK API: Endpoint Connection
Demonstrates how to create, list, get, update, delete, and test endpoint connections.
"""

from datetime import datetime

from _test_helpers import create_test_product
from galtea import (
    EndpointConnectionType,
    Galtea,
    GrpcSchema,
    GrpcSchemaFormat,
    SpanRule,
    StreamAssembly,
    StreamAssemblyMode,
    StreamAssemblyPreset,
    StreamFormat,
    WidgetRule,
)

run_identifier = datetime.now().strftime("%Y%m%d%H%M%S%f")

galtea = Galtea(api_key="YOUR_API_KEY")

# Setup: register a product for this demo
product_id = create_test_product(
    galtea,
    name="Endpoint Connection Demo " + run_identifier,
    description="Demo product for endpoint connection API",
)

# @start create
endpoint_connection = galtea.endpoint_connections.create(
    name="production-chat-api-" + run_identifier,
    product_id=product_id,
    url="https://api.example.com/v1/chat",
    type=EndpointConnectionType.CONVERSATION,
    http_method="POST",
    auth_type="BEARER",
    auth_token="YOUR_AUTH_TOKEN",
    input_template='{"message": "{{ input.user_message }}"}',
    output_mapping={"output": "$.response"},
    timeout=30,
)
# @end create

if endpoint_connection is None:
    raise ValueError("endpoint_connection is None")

endpoint_connection_id = endpoint_connection.id

# @start create_oauth
oauth_connection = galtea.endpoint_connections.create(
    name="oauth-chat-api-" + run_identifier,
    product_id=product_id,
    url="https://api.example.com/v1/chat",
    type=EndpointConnectionType.CONVERSATION,
    auth_type="OAUTH2_CLIENT_CREDENTIALS",
    # Galtea asks this URL for a token and renews it.
    oauth_token_url="https://idp.example.com/oauth2/token",
    oauth_client_id="galtea",
    oauth_client_secret="YOUR_CLIENT_SECRET",
    oauth_scope="agent.call",
    input_template='{"message": "{{ input.user_message }}"}',
    output_mapping={"output": "$.response"},
)
# @end create_oauth

if oauth_connection is None:
    raise ValueError("oauth_connection is None")
assert oauth_connection.oauth_client_secret is None
assert oauth_connection.has_oauth_client_secret is True
galtea.endpoint_connections.delete(endpoint_connection_id=oauth_connection.id)

# @start create_streaming
streaming_connection = galtea.endpoint_connections.create(
    name="streaming-chat-api-" + run_identifier,
    product_id=product_id,
    url="https://api.example.com/v1/chat/completions",
    type=EndpointConnectionType.CONVERSATION,
    auth_type="BEARER",
    auth_token="YOUR_AUTH_TOKEN",
    input_template='{"model": "my-agent", "stream": true, "messages": [{"role": "user", "content": "{{ input.user_message }}"}]}',
    # The output mapping reads the joined reply: { text, byEvent, final, json }.
    output_mapping={"output": "$.text"},
    stream_format=StreamFormat.SSE,
    stream_assembly=StreamAssembly(preset=StreamAssemblyPreset.OPENAI_CHAT_COMPLETIONS),
)
# @end create_streaming

if streaming_connection is None:
    raise ValueError("streaming_connection is None")
assert streaming_connection.stream_format == StreamFormat.SSE
assert streaming_connection.stream_assembly.preset == StreamAssemblyPreset.OPENAI_CHAT_COMPLETIONS

# @start create_streaming_custom
custom_streaming_connection = galtea.endpoint_connections.create(
    name="custom-streaming-api-" + run_identifier,
    product_id=product_id,
    url="https://api.example.com/v1/chat",
    type=EndpointConnectionType.CONVERSATION,
    auth_type="BEARER",
    auth_token="YOUR_AUTH_TOKEN",
    input_template='{"message": "{{ input.user_message }}"}',
    output_mapping={"output": "$.text"},
    stream_format=StreamFormat.SSE,
    # No preset fits this agent, so the settings say where the text is and how to join it.
    stream_assembly=StreamAssembly(
        preset=StreamAssemblyPreset.CUSTOM,
        text_path="$.delta",
        mode=StreamAssemblyMode.APPEND,
        terminal_event="done",
    ),
)
# @end create_streaming_custom

if custom_streaming_connection is None:
    raise ValueError("custom_streaming_connection is None")
assert custom_streaming_connection.stream_assembly.preset == StreamAssemblyPreset.CUSTOM
assert custom_streaming_connection.stream_assembly.text_path == "$.delta"
assert custom_streaming_connection.stream_assembly.mode == StreamAssemblyMode.APPEND
assert custom_streaming_connection.stream_assembly.terminal_event == "done"

# @start create_websocket
websocket_connection = galtea.endpoint_connections.create(
    name="websocket-chat-api-" + run_identifier,
    product_id=product_id,
    url="wss://api.example.com/v1/chat",
    type=EndpointConnectionType.CONVERSATION,
    auth_type="BEARER",
    auth_token="YOUR_AUTH_TOKEN",
    # Sent as one text message on the socket.
    input_template='{"message": "{{ input.user_message }}"}',
    output_mapping={"output": "$.text"},
    stream_format=StreamFormat.WEBSOCKET,
    # Each message holds a piece of the answer in "delta". The reply ends after 2 seconds with no message.
    stream_assembly=StreamAssembly(text_path="$.delta", mode="APPEND", quiet_period_seconds=2),
)
# @end create_websocket

if websocket_connection is None:
    raise ValueError("websocket_connection is None")
assert websocket_connection.stream_format == StreamFormat.WEBSOCKET
assert websocket_connection.stream_assembly.quiet_period_seconds == 2
galtea.endpoint_connections.delete(endpoint_connection_id=websocket_connection.id)

# @start create_grpc
# The schema of the agent: one proto3 file. Read it from your .proto file in your own code.
agent_proto = """
syntax = "proto3";
package assistant.v1;

message ChatRequest {
  string message = 1;
  string session_id = 2;
}

message ChatChunk {
  string delta = 1;
  string session_id = 2;
}

service Assistant {
  rpc Chat(ChatRequest) returns (stream ChatChunk);
}
"""

grpc_connection = galtea.endpoint_connections.create(
    name="grpc-chat-api-" + run_identifier,
    product_id=product_id,
    # The URL path names the method: /<package>.<Service>/<Method>.
    url="https://api.example.com/assistant.v1.Assistant/Chat",
    type=EndpointConnectionType.CONVERSATION,
    auth_type="BEARER",
    auth_token="YOUR_AUTH_TOKEN",
    # The JSON of the request message. Galtea encodes it as a ChatRequest.
    input_template='{"message": "{{ input.user_message }}", "sessionId": "{{ session_id }}"}',
    output_mapping={"output": "$.text", "session_id": "$.final.sessionId"},
    stream_format=StreamFormat.GRPC,
    # Each reply message is one chunk, as JSON with lowerCamelCase names.
    stream_assembly=StreamAssembly(text_path="$.delta", mode="APPEND"),
    grpc_schema=GrpcSchema(format=GrpcSchemaFormat.PROTO, content=agent_proto),
)
# @end create_grpc

if grpc_connection is None:
    raise ValueError("grpc_connection is None")
assert grpc_connection.stream_format == StreamFormat.GRPC
assert grpc_connection.grpc_schema.format == GrpcSchemaFormat.PROTO
assert grpc_connection.has_grpc_client_certificate is False
galtea.endpoint_connections.delete(endpoint_connection_id=grpc_connection.id)

# @start create_span_rules
span_rules_connection = galtea.endpoint_connections.create(
    name="span-rules-chat-api-" + run_identifier,
    product_id=product_id,
    url="https://api.example.com/api/chat",
    type=EndpointConnectionType.CONVERSATION,
    auth_type="BEARER",
    auth_token="YOUR_AUTH_TOKEN",
    input_template='{"message": "{{ input.user_message }}"}',
    output_mapping={"output": "$.text"},
    stream_format=StreamFormat.SSE,
    stream_assembly=StreamAssembly(
        preset=StreamAssemblyPreset.CUSTOM,
        text_path="$.delta",
        mode=StreamAssemblyMode.APPEND,
        event_field="$.type",
        text_event="text",
        terminal_event="done",
    ),
    span_rules=[
        # The call gives the name and the input of the span.
        SpanRule(
            items="$.byEvent.tool_call[*]",
            id="$.call_id",
            name="$.tool",
            type="TOOL",
            input="$.input",
        ),
        # The result has the same id, so it gives the output of the same span.
        SpanRule(
            items="$.byEvent.tool_result[*]",
            id="$.call_id",
            output="$.result",
        ),
    ],
)
# @end create_span_rules

if span_rules_connection is None:
    raise ValueError("span_rules_connection is None")
assert [rule.id for rule in span_rules_connection.span_rules] == ["$.call_id", "$.call_id"]
assert span_rules_connection.span_rules[0].type == "TOOL"
assert span_rules_connection.span_rules[1].output == "$.result"

# @start create_widget_rules
widget_rules_connection = galtea.endpoint_connections.create(
    name="widget-rules-chat-api-" + run_identifier,
    product_id=product_id,
    url="https://api.example.com/api/chat",
    type=EndpointConnectionType.CONVERSATION,
    auth_type="BEARER",
    auth_token="YOUR_AUTH_TOKEN",
    input_template='{"message": "{{ input.user_message }}"}',
    output_mapping={"output": "$.answer"},
    widget_rules=[WidgetRule(path="$.widgets[*]", omit_keys=["gap", "align"])],
)
# @end create_widget_rules

if widget_rules_connection is None:
    raise ValueError("widget_rules_connection is None")
assert widget_rules_connection.widget_rules == [WidgetRule(path="$.widgets[*]", omit_keys=["gap", "align"])]

# @start list
endpoint_connections = galtea.endpoint_connections.list(
    product_ids=[product_id],
    sort_by_created_at="desc",
    limit=10,
)
# @end list

# @start get
endpoint_connection = galtea.endpoint_connections.get(endpoint_connection_id=endpoint_connection_id)
# @end get

# @start get_by_name
endpoint_connection = galtea.endpoint_connections.get_by_name(
    name="production-chat-api-" + run_identifier,
    product_id=product_id,
)
# @end get_by_name

# @start update
endpoint_connection = galtea.endpoint_connections.update(
    endpoint_connection_id=endpoint_connection_id,
    timeout=60,
    rate_limit=100,
)
# @end update

# test() makes a real HTTP request to the endpoint URL.
# The API handles connection failures gracefully (returns success=False),
# but we wrap in try/except to ensure cleanup (delete) always runs.
try:
    # @start test
    test_result = galtea.endpoint_connections.test(
        id=endpoint_connection_id,
    )
    # @end test

    # @start test_no_id
    test_result = galtea.endpoint_connections.test(
        product_id=product_id,
        url="https://api.example.com/v1/chat",
        http_method="POST",
        auth_type="BEARER",
        auth_token="YOUR_AUTH_TOKEN",
        input_template='{"message": "{{ input.user_message }}"}',
        output_mapping={"output": "$.response"},
        type=EndpointConnectionType.CONVERSATION,
        timeout=30,
    )
    # @end test_no_id

    # @start test_streaming
    test_result = galtea.endpoint_connections.test(id=streaming_connection.id)
    # On a streamed reply, test_result.response is the joined object { text, byEvent, final, json }.
    # @end test_streaming

    # @start test_span_rules
    test_result = galtea.endpoint_connections.test(id=span_rules_connection.id)
    for span in test_result.spans or []:
        print(span.type, span.name, span.input_data, span.output_data)
    for refusal in test_result.span_refusals or []:
        print(f"{refusal.source} rule {refusal.rule_index} gave no span {refusal.count} times: {refusal.reason}")
    # @end test_span_rules
except Exception as error:
    print(f"test() did not reach the example endpoint: {error}")

# @start update_streaming_off
streaming_connection = galtea.endpoint_connections.update(
    endpoint_connection_id=streaming_connection.id,
    stream_format=None,
    stream_assembly=None,
)
# @end update_streaming_off

assert streaming_connection.stream_format is None
assert streaming_connection.stream_assembly is None

# @start delete
galtea.endpoint_connections.delete(endpoint_connection_id=endpoint_connection_id)
# @end delete
galtea.endpoint_connections.delete(endpoint_connection_id=streaming_connection.id)
galtea.endpoint_connections.delete(endpoint_connection_id=custom_streaming_connection.id)
galtea.endpoint_connections.delete(endpoint_connection_id=span_rules_connection.id)
galtea.endpoint_connections.delete(endpoint_connection_id=widget_rules_connection.id)

# === Cleanup ===
galtea.products.delete(product_id=product_id)
