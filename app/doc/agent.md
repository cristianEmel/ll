# Agent API Documentation

## Agent Endpoints

The Agent API allows you to manage AI agents that handle customer conversations. Agents are configured with specific models, personalities, and capabilities to provide personalized customer service.

### Base URL
```
http://localhost:8003/agent
```

---

## Endpoints Overview

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/agent` | Create a new agent |
| GET | `/agent` | List all agents with pagination |

---

## 1. Create Agent

**Endpoint:** `POST /agent`

**Description:** Creates a new AI agent with specified configuration. Agents require a primary model, retriever model, and ChromaDB collection. Auxiliary models are optional for ensemble functionality.

### Request Body

```json
{
  "name": "string",
  "sex": "string",
  "country": "string",
  "model_id": "integer",
  "first_auxiliary_model_id": "integer",
  "second_auxiliary_model_id": "integer",
  "retriever_model_id": "integer",
  "params": "object",
  "retriever_chroma": "string"
}
```

#### Fields:
- **`name`** (string, required): Display name for the agent
  - Examples: `"Customer Support Agent"`, `"Technical Support Bot"`, `"Sales Assistant"`
- **`sex`** (string, required): Agent gender for personalized responses
  - Valid values: `"male"`, `"female"`
- **`country`** (string, optional): Agent's country for localized language
  - Examples: `"Chile"`, `"Mexico"`, `"Argentina"`, `"Colombia"`
- **`model_id`** (integer, required): ID of the primary conversational model
- **`first_auxiliary_model_id`** (integer, optional): ID of first supporting model for ensemble
- **`second_auxiliary_model_id`** (integer, optional): ID of second supporting model for ensemble
- **`retriever_model_id`** (integer, required): ID of embedding model for vector search
- **`params`** (object, optional): Additional configuration parameters
- **`retriever_chroma`** (string, required): Name of ChromaDB collection for vector search

### Response

**Status Code:** `201 Created`

```json
{
  "id": 1,
  "name": "Customer Support Agent",
  "sex": "female",
  "country": "Chile",
  "model_id": 1,
  "first_auxiliary_model_id": 2,
  "second_auxiliary_model_id": 3,
  "retriever_model_id": 4,
  "params": {
    "max_tokens": 2000,
    "response_style": "professional"
  },
  "retriever_chroma": "email_collection"
}
```

### Error Responses

**Status Code:** `404 Not Found` - Model not found
```json
{
  "detail": "Model with id 999 not found"
}
```

**Status Code:** `404 Not Found` - ChromaDB collection not found
```json
{
  "detail": "ChromaDB collection 'nonexistent_collection' not found. Please create the collection first using /vector/create-collection endpoint."
}
```

### Example Request

```bash
curl -X POST "http://localhost:8003/agent" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Customer Support Agent",
    "sex": "female",
    "country": "Chile",
    "model_id": 1,
    "first_auxiliary_model_id": 2,
    "second_auxiliary_model_id": 3,
    "retriever_model_id": 4,
    "params": {
      "max_tokens": 2000,
      "response_style": "professional"
    },
    "retriever_chroma": "email_collection"
  }'
```

---

## 2. List Agents

**Endpoint:** `GET /agent`

**Description:** Retrieves a paginated list of all available agents in the system.

### Query Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `skip` | integer | 0 | Number of records to skip |
| `limit` | integer | 100 | Maximum number of records to return |

### Response

**Status Code:** `200 OK`

```json
{
  "agents": [
    {
      "id": 1,
      "name": "Customer Support Agent",
      "sex": "female",
      "country": "Chile",
      "model_id": 1,
      "first_auxiliary_model_id": 2,
      "second_auxiliary_model_id": 3,
      "retriever_model_id": 4,
      "params": {
        "max_tokens": 2000,
        "response_style": "professional"
      },
      "retriever_chroma": "email_collection"
    },
    {
      "id": 2,
      "name": "Technical Support Bot",
      "sex": "male",
      "country": "Mexico",
      "model_id": 5,
      "first_auxiliary_model_id": null,
      "second_auxiliary_model_id": null,
      "retriever_model_id": 6,
      "params": {},
      "retriever_chroma": "technical_docs"
    }
  ],
  "total": 15
}
```

### Example Request

```bash
# Get first 10 agents
curl "http://localhost:8003/agent?skip=0&limit=10"

# Get all agents (default pagination)
curl "http://localhost:8003/agent"
```

---

## Agent Configuration Guide

### Agent Architecture

Each agent consists of multiple components:

```
┌─────────────────────────────────────────┐
│                Agent                    │
├─────────────────────────────────────────┤
│ Primary Model (required)                │
│ ├─ Main conversation handling           │
│ └─ Response generation                  │
│                                         │
│ Auxiliary Models (optional)             │
│ ├─ Intent classification ensemble       │
│ └─ Response validation                  │
│                                         │
│ Retriever Model (required)              │
│ ├─ Text embedding generation            │
│ └─ Vector similarity search             │
│                                         │
│ ChromaDB Collection (required)          │
│ ├─ Vector storage                       │
│ └─ Similarity search                    │
└─────────────────────────────────────────┘
```

### Model Roles

| Model Type | Purpose | Required | Description |
|------------|---------|----------|-------------|
| **Primary Model** | Main conversation | ✅ Yes | Handles customer responses and conversation flow |
| **First Auxiliary** | Ensemble voting | ❌ No | Supports intent classification accuracy |
| **Second Auxiliary** | Ensemble voting | ❌ No | Additional ensemble member for consensus |
| **Retriever Model** | Vector search | ✅ Yes | Generates embeddings for similarity search |

### Gender and Localization

Agents adapt their communication style based on:

- **Gender (`sex`)**: Affects language patterns and self-reference
  - `"male"`: Uses masculine language forms
  - `"female"`: Uses feminine language forms

- **Country**: Influences regional expressions and cultural context
  - `"Chile"`: Uses Chilean Spanish expressions
  - `"Mexico"`: Uses Mexican Spanish expressions
  - `"Argentina"`: Uses Argentinian Spanish expressions
  - `"Colombia"`: Uses Colombian Spanish expressions

### ChromaDB Integration

Agents require a valid ChromaDB collection for:
- **Context Retrieval**: Finding relevant conversation examples
- **Intent Classification**: Improving accuracy with similar cases
- **Response Enhancement**: Using historical data for better responses

---

## Validation Rules

### Model Validation
- **Primary Model**: Must exist in the models table
- **Auxiliary Models**: Must exist if provided (optional)
- **Retriever Model**: Must exist (required field)

### ChromaDB Validation
- **Collection Existence**: Collection must exist in ChromaDB
- **Collection Access**: System must be able to connect to ChromaDB
- **Error Handling**: Graceful fallback if validation fails

### Business Rules
- **Unique Names**: Agent names should be descriptive and unique
- **Model Compatibility**: Ensure models are compatible with intended use
- **Resource Allocation**: Consider computational requirements

---

## Agent Lifecycle

### 1. Prerequisites
Before creating an agent:
1. **Create Models**: Ensure all required models exist
2. **Create Collection**: Set up ChromaDB collection with vector data
3. **Validate Setup**: Verify models and collections are accessible

### 2. Creation Process
1. **Validate Models**: Check all referenced models exist
2. **Validate Collection**: Verify ChromaDB collection exists
3. **Create Agent**: Store configuration in database
4. **Initialize**: Agent becomes available for conversations

### 3. Usage
- **Conversation Handling**: Agent processes customer messages
- **Intent Classification**: Uses ensemble models for accuracy
- **Context Retrieval**: Searches vector database for relevant examples
- **Response Generation**: Creates personalized responses

---

## Integration Examples

### Basic Agent Setup

```bash
# 1. Create required models
curl -X POST "http://localhost:8003/model" \
  -d '{"name": "deepseek-r1:32b", "is_thinking": true, "temperature": 0.7}'

curl -X POST "http://localhost:8003/model" \
  -d '{"name": "nomic-embed-text", "is_thinking": false, "temperature": 0.0}'

# 2. Create vector collection
curl -X POST "http://localhost:8003/model/create-collection" \
  -d '{"data_type": "email", "model_id": 2}'

# 3. Create agent
curl -X POST "http://localhost:8003/agent" \
  -d '{
    "name": "Support Agent Chile",
    "sex": "female",
    "country": "Chile",
    "model_id": 1,
    "retriever_model_id": 2,
    "retriever_chroma": "email_collection"
  }'
```

### Advanced Agent with Ensemble

```bash
# Create agent with multiple models for ensemble voting
curl -X POST "http://localhost:8003/agent" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Advanced Support Agent",
    "sex": "male",
    "country": "Mexico",
    "model_id": 1,
    "first_auxiliary_model_id": 2,
    "second_auxiliary_model_id": 3,
    "retriever_model_id": 4,
    "params": {
      "max_response_length": 500,
      "formality_level": "high",
      "emoji_usage": true
    },
    "retriever_chroma": "email_collection"
  }'
```

---

## Error Handling

All endpoints return standard HTTP status codes:

- **200 OK** - Successful operation
- **201 Created** - Agent created successfully
- **400 Bad Request** - Invalid request data
- **404 Not Found** - Model or collection not found
- **422 Unprocessable Entity** - Validation errors
- **500 Internal Server Error** - Server error

### Common Error Scenarios

1. **Missing Model**: Referenced model doesn't exist
2. **Missing Collection**: ChromaDB collection not found
3. **Invalid Gender**: Sex field contains invalid value
4. **Connection Issues**: Cannot connect to ChromaDB

### Error Response Format

```json
{
  "detail": "Error description with specific guidance"
}
```

---

## Performance Considerations

### Model Selection
- **Primary Model**: Choose based on conversation quality requirements
- **Auxiliary Models**: Add for better intent classification accuracy
- **Retriever Model**: Select embedding model optimized for your data

### Resource Usage
- **Memory**: More models = higher memory usage
- **Latency**: Ensemble models increase response time
- **Accuracy**: Multiple models improve classification accuracy

### Optimization Tips
- **Start Simple**: Begin with primary + retriever models only
- **Add Ensemble**: Include auxiliary models for better accuracy
- **Monitor Performance**: Track response times and accuracy metrics
- **Scale Gradually**: Add complexity based on actual needs

---

## Security and Best Practices

### 1. Agent Configuration
- **Descriptive Names**: Use clear, meaningful agent names
- **Appropriate Models**: Match model capabilities to agent purpose
- **Resource Limits**: Set reasonable parameters to prevent abuse

### 2. Data Privacy
- **Customer Data**: Agents handle sensitive customer information
- **Model Access**: Ensure models comply with data protection requirements
- **Audit Trail**: Track agent creation and modifications

### 3. Operational Security
- **Model Validation**: Verify models are available and functional
- **Collection Security**: Protect ChromaDB collections from unauthorized access
- **Parameter Validation**: Sanitize and validate all input parameters

---

## Troubleshooting

### Common Issues

1. **"Model not found"**
   - **Solution**: Create the model first using `/model` endpoint
   - **Check**: Verify model ID exists in models table

2. **"ChromaDB collection not found"**
   - **Solution**: Create collection using `/model/create-collection`
   - **Check**: List available collections to verify name

3. **"Agent creation fails"**
   - **Check**: All required fields are provided
   - **Verify**: All referenced models exist
   - **Confirm**: ChromaDB is accessible and collection exists

### Debugging Steps

1. **List Available Models**: `GET /model`
2. **List Available Collections**: `GET /vector/collections`
3. **Verify Agent Configuration**: Check all required fields
4. **Test Model Access**: Ensure LLM server is running
5. **Check ChromaDB**: Verify database connectivity

---

## Notes

- **Model References**: All model fields reference the models table by ID
- **Required Fields**: `model_id`, `retriever_model_id`, and `retriever_chroma` are mandatory
- **Validation**: System validates all dependencies before creation
- **Ensemble Support**: Up to 3 models can be used for intent classification
- **Localization**: Country and gender settings affect response style

---

## Future Enhancements

Potential improvements to the Agent API:

- **Agent Updates**: Add endpoint to modify agent configuration
- **Agent Deletion**: Add endpoint to remove agents
- **Performance Metrics**: Track agent response quality and speed
- **A/B Testing**: Support for testing different agent configurations
- **Bulk Operations**: Create multiple agents with batch endpoint
