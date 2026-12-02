# Build the body with jq: --rawfile puts the text of assistant.proto in one JSON string
jq -n --rawfile proto assistant.proto '{
  productId: "YOUR_PRODUCT_ID",
  name: "grpc-chat-api",
  type: "CONVERSATION",
  url: "https://api.example.com/assistant.v1.Assistant/Chat",
  httpMethod: "POST",
  authType: "BEARER",
  authToken: "YOUR_AUTH_TOKEN",
  inputTemplate: "{\"message\": \"{{ input.user_message }}\", \"sessionId\": \"{{ session_id }}\"}",
  outputMapping: { output: "$.text", session_id: "$.final.sessionId" },
  streamFormat: "GRPC",
  streamAssembly: { preset: "CUSTOM", textPath: "$.delta", mode: "APPEND" },
  grpcSchema: { format: "PROTO", content: $proto }
}' > grpc-connection.json

galtea endpoint-connections create < grpc-connection.json
