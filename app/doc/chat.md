# Chat API Documentation

## Chat Endpoints

The Chat API provides the core conversational functionality, allowing you to start conversations and exchange messages with AI agents. The system handles intent classification, context retrieval, and personalized response generation.

### Base URL
```
http://localhost:8003/chat
```

---

## Endpoints Overview

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/chat` | Start a new conversation and get initial greeting |
| POST | `/chat/{conversation_id}/conversation` | Send a message to an existing conversation |

---

## 1. Start Conversation

**Endpoint:** `POST /chat`

**Description:** Initiates a new conversation with an AI agent. Creates a conversation record, stores customer and environment data, and returns an initial greeting message from the agent.

### Request Body

```json
{
  "customer": {
    "customer_id": "integer",
    "first_name": "string",
    "last_name": "string",
    "type_customer": "integer",
    "document_number": "string",
    "email": "string",
    "phone": "string",
    "address": "string",
    "address_brujula_id": "integer",
    "complement_direction": "string"
  },
  "environment": {
    "url": "string",
    "token": "string"
  },
  "channel": "string",
  "agent_id": "integer",
  "status": "string"
}
```

#### Fields:

**Customer Object (required):**
- **`customer_id`** (integer, required): Unique customer identifier
- **`first_name`** (string, required): Customer's first name
- **`last_name`** (string, optional): Customer's last name
- **`type_customer`** (integer, optional): Customer type classification
- **`document_number`** (string, optional): Customer's document/ID number
- **`email`** (string, optional): Customer's email address
- **`phone`** (string, optional): Customer's phone number
- **`address`** (string, optional): Customer's address
- **`address_brujula_id`** (integer, optional): Address reference ID
- **`complement_direction`** (string, optional): Additional address details

**Environment Object (required):**
- **`url`** (string, required): External API base URL for customer data
- **`token`** (string, required): Authentication token for external API

**Conversation Settings:**
- **`channel`** (string, required): Communication channel
  - Valid values: `"whatsapp"`, `"email"`
- **`agent_id`** (integer, required): ID of the agent to handle the conversation
- **`status`** (string, optional): Initial conversation status
  - Default: `"active"`
  - Valid values: `"active"`, `"inactive"`

### Response

**Status Code:** `201 Created`

```json
{
  "id": 1,
  "message": "¡Hola María! Mi nombre es Carlos y soy del equipo de Chile. Es un gusto saludarle y estoy aquí para ayudarle con todas sus consultas sobre su servicio. ¿En qué le puedo ayudar el día de hoy?"
}
```

#### Response Fields:
- **`id`** (integer): Unique conversation identifier
- **`message`** (string): Initial greeting message from the agent

### Error Responses

**Status Code:** `404 Not Found` - Agent not found
```json
{
  "detail": "Agent with id 999 not found"
}
```

**Status Code:** `400 Bad Request` - Invalid channel
```json
{
  "detail": "Invalid channel value"
}
```

### Example Request

```bash
curl -X POST "http://localhost:8003/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "customer": {
      "customer_id": 12345,
      "first_name": "María",
      "last_name": "González",
      "email": "maria.gonzalez@email.com",
      "phone": "+56912345678",
      "address": "Av. Providencia 123, Santiago"
    },
    "environment": {
      "url": "https://api-matrix-development.multifiberapp.com",
      "token": "your-api-token"
    },
    "channel": "whatsapp",
    "agent_id": 1
  }'
```

---

## 2. Send Message

**Endpoint:** `POST /chat/{conversation_id}/conversation`

**Description:** Sends a message to an existing conversation. The system classifies the intent, retrieves relevant context, and generates an appropriate response using the assigned agent.

### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `conversation_id` | integer | The ID of the conversation to send message to |

### Request Body

```json
{
  "message": "string"
}
```

#### Fields:
- **`message`** (string, required): The customer's message text

### Response

**Status Code:** `200 OK`

```json
{
  "response": "saldo",
  "escalate": false,
  "message": "Hola María, he consultado tu saldo y actualmente tienes $15,000 pesos chilenos pendientes de pago. Puedes realizar el pago a través de transferencia bancaria o en nuestras oficinas. ¿Te gustaría que te ayude con las opciones de pago?",
  "extra_data": {}
}
```

#### Response Fields:
- **`response`** (string): Classified intent category
  - Possible values: `"saldo"`, `"boletasimpagas"`, `"ultimaboleta"`, `"cambiarplan"`, `"nuevoservicio"`, `"fin"`, `"otro"`
- **`escalate`** (boolean): Whether the conversation should be escalated to human agent
- **`message`** (string): Agent's response message to the customer
- **`extra_data`** (object): Additional data related to the response

### Error Responses

**Status Code:** `400 Bad Request` - Conversation not found or inactive
```json
{
  "detail": "Conversation with id 999 not found"
}
```

**Status Code:** `400 Bad Request` - Missing customer data
```json
{
  "detail": "Customer or environment data not found in conversation"
}
```

### Example Request

```bash
curl -X POST "http://localhost:8003/chat/1/conversation" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Hola, quisiera consultar mi saldo pendiente"
  }'
```

---

## Conversation Flow

### 1. Conversation Initialization

```mermaid
sequenceDiagram
    participant Client
    participant API
    participant Agent
    participant Database

    Client->>API: POST /chat (customer + environment + agent_id)
    API->>Database: Create conversation record
    API->>Agent: Generate initial greeting
    Agent->>API: Initial message
    API->>Database: Store initial message
    API->>Client: Return conversation_id + greeting
```

### 2. Message Exchange

```mermaid
sequenceDiagram
    participant Client
    participant API
    participant Ensemble
    participant Agent
    participant Database
    participant VectorDB

    Client->>API: POST /chat/{id}/conversation (message)
    API->>Database: Retrieve conversation + customer data
    API->>Ensemble: Classify intent
    Ensemble->>VectorDB: Search similar conversations
    VectorDB->>Ensemble: Return relevant examples
    Ensemble->>API: Return intent classification
    API->>Agent: Generate response
    Agent->>API: Return personalized message
    API->>Database: Store message exchange
    API->>Client: Return response + escalation status
```

---

## Intent Classification

The system automatically classifies customer messages into the following categories:

| Intent | Description | Escalation | Example Messages |
|--------|-------------|------------|------------------|
| `saldo` | Balance inquiry | No | "¿Cuál es mi saldo?", "Quiero saber cuánto debo" |
| `boletasimpagas` | Unpaid bills | No | "¿Qué boletas tengo pendientes?", "Facturas sin pagar" |
| `ultimaboleta` | Last bill request | No | "Envíame mi última boleta", "Necesito la factura actual" |
| `cambiarplan` | Plan change | Yes | "Quiero cambiar mi plan", "Upgrade de servicio" |
| `nuevoservicio` | New service | Yes | "Contratar nuevo servicio", "Añadir línea" |
| `fin` | End conversation | No | "Gracias", "Hasta luego", "Ya terminé" |
| `otro` | Other inquiries | Yes | General questions not matching above categories |

### Escalation Logic

Messages are escalated to human agents when:
- Intent is classified as `"cambiarplan"`, `"nuevoservicio"`, or `"otro"`
- Complex issues requiring human intervention
- Agent confidence is below threshold

---

## Customer Data Structure

### Customer Object

The customer object contains comprehensive customer information:

```json
{
  "customer_id": 12345,
  "first_name": "María",
  "last_name": "González",
  "type_customer": 1,
  "document_number": "12345678-9",
  "email": "maria.gonzalez@email.com",
  "phone": "+56912345678",
  "address": "Av. Providencia 123",
  "address_brujula_id": 456,
  "complement_direction": "Depto 4B, Santiago"
}
```

### Environment Object

The environment object provides API configuration:

```json
{
  "url": "https://api-matrix-development.multifiberapp.com",
  "token": "your-authentication-token"
}
```

---

## Channel-Specific Behavior

### WhatsApp Channel
- **Informal tone**: Uses casual language and expressions
- **Emoji support**: Includes relevant emojis in responses
- **Abbreviations**: Uses common WhatsApp abbreviations
- **Quick responses**: Optimized for mobile conversation

### Email Channel
- **Formal tone**: Professional business language
- **Structured format**: Well-organized response format
- **Complete information**: Detailed explanations
- **Professional closing**: Proper email etiquette

---

## Agent Personalization

Agents adapt their responses based on:

### Agent Characteristics
- **Name**: Agent introduces themselves by name
- **Gender**: Language patterns match agent's gender
- **Country**: Uses regional expressions and cultural context

### Response Adaptation
```json
// Chilean female agent example
{
  "greeting": "¡Hola! Mi nombre es Carmen y soy del equipo de Chile.",
  "expressions": ["un gusto saludarle", "¿en qué le puedo ayudar?"],
  "style": "formal but warm"
}

// Mexican male agent example
{
  "greeting": "¡Buenos días! Mi nombre es Carlos y soy del equipo de México.",
  "expressions": ["es un placer atenderle", "¿en qué le puedo servir?"],
  "style": "respectful and courteous"
}
```

---

## Context and Memory

### Conversation History
- **Persistent Storage**: All messages stored in database
- **Context Retrieval**: Previous messages inform current responses
- **Continuity**: Agents maintain conversation context
- **Escalation Tracking**: History preserved during escalations

### Vector Search Integration
- **Similar Conversations**: Finds relevant historical examples
- **Intent Enhancement**: Improves classification accuracy
- **Response Quality**: Uses successful past interactions
- **Learning**: System improves over time with more data

---

## Error Handling

### Common Error Scenarios

1. **Invalid Conversation ID**
   ```json
   {
     "detail": "Conversation with id 999 not found"
   }
   ```

2. **Inactive Conversation**
   ```json
   {
     "detail": "Conversation with id 123 not found"
   }
   ```

3. **Missing Customer Data**
   ```json
   {
     "detail": "Customer or environment data not found in conversation"
   }
   ```

4. **Agent Not Found**
   ```json
   {
     "detail": "Agent with id 999 not found"
   }
   ```

### Status Codes

- **200 OK** - Message processed successfully
- **201 Created** - Conversation created successfully
- **400 Bad Request** - Invalid request or conversation not found
- **404 Not Found** - Agent or conversation not found
- **500 Internal Server Error** - Server processing error

---

## Integration Examples

### Complete Conversation Flow

```bash
# 1. Start conversation
CONVERSATION_RESPONSE=$(curl -s -X POST "http://localhost:8003/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "customer": {
      "customer_id": 12345,
      "first_name": "María",
      "last_name": "González",
      "email": "maria@email.com"
    },
    "environment": {
      "url": "https://api-matrix-development.multifiberapp.com",
      "token": "your-token"
    },
    "channel": "whatsapp",
    "agent_id": 1
  }')

# Extract conversation ID
CONVERSATION_ID=$(echo $CONVERSATION_RESPONSE | jq -r '.id')

# 2. Send customer message
curl -X POST "http://localhost:8003/chat/$CONVERSATION_ID/conversation" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Hola, quisiera consultar mi saldo"
  }'

# 3. Continue conversation
curl -X POST "http://localhost:8003/chat/$CONVERSATION_ID/conversation" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "¿Puedo pagar por transferencia?"
  }'
```

### Channel-Specific Examples

**WhatsApp Conversation:**
```bash
curl -X POST "http://localhost:8003/chat" \
  -d '{
    "customer": {"customer_id": 123, "first_name": "Carlos"},
    "environment": {"url": "https://api.example.com", "token": "token"},
    "channel": "whatsapp",
    "agent_id": 1
  }'
# Response: "¡Hola Carlos! 👋 Soy Ana del equipo de Chile..."
```

**Email Conversation:**
```bash
curl -X POST "http://localhost:8003/chat" \
  -d '{
    "customer": {"customer_id": 123, "first_name": "Carlos"},
    "environment": {"url": "https://api.example.com", "token": "token"},
    "channel": "email",
    "agent_id": 1
  }'
# Response: "Estimado Carlos, Mi nombre es Ana y formo parte del equipo..."
```

---

## Advanced Features

### Intent Classification System

The system uses an **ensemble approach** for intent classification:

1. **Vector Search**: Finds similar historical conversations
2. **Multi-Model Voting**: Uses multiple AI models for consensus
3. **Confidence Scoring**: Provides confidence levels for classifications
4. **Fallback Handling**: Defaults to "otro" for unclear intents

### Response Generation Process

1. **Intent Classification**: Determine customer's intent
2. **Context Retrieval**: Get relevant conversation history
3. **Data Enrichment**: Fetch additional data if needed (balance, bills, etc.)
4. **Template Processing**: Apply appropriate response template
5. **Personalization**: Adapt for agent characteristics and channel
6. **Response Delivery**: Return personalized message to customer

### Conversation State Management

- **Active Conversations**: Can receive new messages
- **Inactive Conversations**: Closed, no longer accept messages
- **Escalated Conversations**: Marked for human agent intervention
- **Context Preservation**: Full message history maintained

---

## Performance Considerations

### Response Times
- **Simple Intents**: 1-3 seconds (saldo, boletasimpagas)
- **Complex Intents**: 3-7 seconds (cambiarplan, nuevoservicio)
- **Vector Search**: Adds 0.5-1 second for context retrieval
- **Ensemble Classification**: Adds 1-2 seconds for accuracy

### Optimization Strategies
- **Model Selection**: Choose faster models for real-time requirements
- **Caching**: Implement response caching for common queries
- **Async Processing**: Use background tasks for non-urgent operations
- **Resource Scaling**: Scale models based on conversation volume

---

## Security and Privacy

### Data Protection
- **Customer Data**: Encrypted storage of sensitive information
- **Token Security**: Secure handling of authentication tokens
- **Conversation Privacy**: Access control for conversation data
- **Audit Logging**: Track all conversation activities

### API Security
- **Input Validation**: Sanitize all customer inputs
- **Rate Limiting**: Prevent abuse of conversation endpoints
- **Authentication**: Secure agent and customer identification
- **Error Handling**: Avoid exposing sensitive system information

---

## Monitoring and Analytics

### Conversation Metrics
- **Response Time**: Track agent response latency
- **Intent Accuracy**: Monitor classification success rates
- **Escalation Rates**: Track human handoff frequency
- **Customer Satisfaction**: Measure conversation outcomes

### Agent Performance
- **Message Quality**: Evaluate response appropriateness
- **Resolution Rate**: Track successful conversation completions
- **Error Frequency**: Monitor system errors and failures
- **Usage Patterns**: Analyze conversation volume and timing

---

## Best Practices

### 1. Conversation Design
- **Clear Intents**: Design clear intent categories
- **Escalation Paths**: Define when to escalate to humans
- **Context Preservation**: Maintain conversation continuity
- **Error Recovery**: Handle system errors gracefully

### 2. Agent Configuration
- **Appropriate Models**: Match model capabilities to use case
- **Cultural Sensitivity**: Configure agents for target demographics
- **Response Quality**: Test and validate agent responses
- **Performance Tuning**: Optimize for speed vs quality balance

### 3. Customer Experience
- **Personalization**: Use customer data for personalized responses
- **Channel Optimization**: Adapt communication style to channel
- **Quick Resolution**: Provide fast, accurate responses
- **Seamless Escalation**: Smooth handoff to human agents when needed

---

## Troubleshooting

### Common Issues

1. **"Conversation not found"**
   - **Check**: Conversation ID is valid
   - **Verify**: Conversation is still active
   - **Solution**: Use correct conversation ID from initial response

2. **"Agent not found"**
   - **Check**: Agent ID exists in system
   - **Verify**: Agent is properly configured
   - **Solution**: Create agent or use existing agent ID

3. **"Classification errors"**
   - **Check**: Vector database is accessible
   - **Verify**: Agent models are running
   - **Solution**: Restart services or check model availability

### Debugging Steps

1. **Verify Agent**: `GET /agent/{agent_id}`
2. **Check Models**: `GET /model` (verify agent's models exist)
3. **Test Vector Search**: Check ChromaDB collections
4. **Review Logs**: Check application logs for detailed errors
5. **Validate Data**: Ensure customer and environment data is complete

---

## Notes

- **Stateful Conversations**: Each conversation maintains its own context and history
- **Agent Binding**: Conversations are bound to specific agents throughout their lifecycle
- **Data Persistence**: Customer and environment data stored with conversation
- **Intent Memory**: System learns from conversation patterns over time
- **Multi-Channel Support**: Same agent can handle different communication channels

---

## Future Enhancements

Planned improvements for the Chat API:

- **Conversation Management**: Add endpoints to list, update, and close conversations
- **Message History**: Add endpoint to retrieve conversation history
- **Real-time Updates**: WebSocket support for live conversations
- **Conversation Analytics**: Detailed metrics and reporting
- **Multi-language Support**: Support for additional languages beyond Spanish
