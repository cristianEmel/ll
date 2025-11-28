# Model API Documentation

## Model Endpoints

The Model API allows you to manage AI models that can be used by agents. Models define the LLM configuration including name, reasoning capabilities, and temperature settings.

### Base URL
```
http://localhost:8003/model
```

---

## Endpoints Overview

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/model` | Create a new model |
| GET | `/model` | List all models with pagination |
| PUT | `/model/{model_id}` | Update model settings (is_thinking & temperature only) |
| DELETE | `/model/{model_id}` | Delete a model |
| POST | `/model/create-collection` | Create vector collection using model |

---

## 1. Create Model

**Endpoint:** `POST /model`

**Description:** Creates a new AI model configuration. Model names must be unique across the system.

### Request Body

```json
{
  "name": "string",
  "is_thinking": "boolean",
  "temperature": "number"
}
```

#### Fields:
- **`name`** (string, required): Unique name for the model
  - Examples: `"deepseek-r1:32b-qwen-distill-q4_K_M"`, `"gpt-4"`, `"llama2:7b"`
- **`is_thinking`** (boolean, optional): Whether the model supports reasoning/thinking mode
  - Default: `false`
- **`temperature`** (number, optional): Model temperature for response randomness
  - Range: `0.0` to `2.0`
  - Default: `0.7`

### Response

**Status Code:** `201 Created`

```json
{
  "id": 1,
  "name": "deepseek-r1:32b-qwen-distill-q4_K_M",
  "is_thinking": true,
  "temperature": 0.7,
  "created_at": "2025-09-25T10:30:00Z",
  "updated_at": "2025-09-25T10:30:00Z"
}
```

### Error Responses

**Status Code:** `400 Bad Request`
```json
{
  "detail": "Model with name 'deepseek-r1:32b-qwen-distill-q4_K_M' already exists"
}
```

### Example Request

```bash
curl -X POST "http://localhost:8003/model" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "deepseek-r1:32b-qwen-distill-q4_K_M",
    "is_thinking": true,
    "temperature": 0.7
  }'
```

---

## 2. List Models

**Endpoint:** `GET /model`

**Description:** Retrieves a paginated list of all available models in the system.

### Query Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `skip` | integer | 0 | Number of records to skip |
| `limit` | integer | 100 | Maximum number of records to return |

### Response

**Status Code:** `200 OK`

```json
{
  "models": [
    {
      "id": 1,
      "name": "deepseek-r1:32b-qwen-distill-q4_K_M",
      "is_thinking": true,
      "temperature": 0.7,
      "created_at": "2025-09-25T10:30:00Z",
      "updated_at": "2025-09-25T10:30:00Z"
    },
    {
      "id": 2,
      "name": "gpt-4",
      "is_thinking": false,
      "temperature": 0.5,
      "created_at": "2025-09-25T10:31:00Z",
      "updated_at": "2025-09-25T10:31:00Z"
    }
  ],
  "total": 5
}
```

### Example Request

```bash
# Get first 10 models
curl "http://localhost:8003/model?skip=0&limit=10"

# Get all models (default pagination)
curl "http://localhost:8003/model"
```

---

## 3. Update Model

**Endpoint:** `PUT /model/{model_id}`

**Description:** Updates an existing model's configuration. Only `is_thinking` and `temperature` fields can be updated. The model name cannot be changed to maintain referential integrity.

### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `model_id` | integer | The ID of the model to update |

### Request Body

```json
{
  "is_thinking": "boolean",
  "temperature": "number"
}
```

#### Fields:
- **`is_thinking`** (boolean, required): Whether the model supports reasoning mode
- **`temperature`** (number, required): Model temperature (0.0 to 2.0)

### Response

**Status Code:** `200 OK`

```json
{
  "id": 1,
  "name": "deepseek-r1:32b-qwen-distill-q4_K_M",
  "is_thinking": false,
  "temperature": 0.3,
  "created_at": "2025-09-25T10:30:00Z",
  "updated_at": "2025-09-25T11:45:00Z"
}
```

### Error Responses

**Status Code:** `404 Not Found`
```json
{
  "detail": "Model with id 999 not found"
}
```

### Example Request

```bash
curl -X PUT "http://localhost:8003/model/1" \
  -H "Content-Type: application/json" \
  -d '{
    "is_thinking": false,
    "temperature": 0.3
  }'
```

---

## 4. Delete Model

**Endpoint:** `DELETE /model/{model_id}`

**Description:** Deletes a model from the system. The operation will fail if any agents are currently using this model as their primary, auxiliary, or retriever model.

### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `model_id` | integer | The ID of the model to delete |

### Response

**Status Code:** `200 OK`

```json
{
  "message": "Model with id 1 deleted successfully"
}
```

### Error Responses

**Status Code:** `404 Not Found`
```json
{
  "detail": "Model with id 999 not found"
}
```

**Status Code:** `400 Bad Request`
```json
{
  "detail": "Cannot delete model: 3 agent(s) are using this model"
}
```

### Example Request

```bash
curl -X DELETE "http://localhost:8003/model/1"
```

---

## 5. Create Vector Collection

**Endpoint:** `POST /model/create-collection`

**Description:** Creates a new vector collection using the specified model for embeddings. The collection name is automatically generated based on the model name and data type.

### Request Body

```json
{
  "data_type": "string",
  "model_id": "integer"
}
```

#### Fields:
- **`data_type`** (string, required): Type of data for the collection
  - Valid values: `"email"`, `"whatsapp"`
- **`model_id`** (integer, required): ID of the model to use for embeddings

### Response

**Status Code:** `201 Created`

```json
{
  "success": true,
  "collection_name": "email_deepseek-r1_collection",
  "documents_processed": 1250
}
```

### Error Responses

**Status Code:** `404 Not Found`
```json
{
  "detail": "Model with id 999 not found"
}
```

### Example Request

```bash
curl -X POST "http://localhost:8003/model/create-collection" \
  -H "Content-Type: application/json" \
  -d '{
    "data_type": "email",
    "model_id": 3
  }'
```

---

## Model Configuration Guide

### Model Types

Models in this system can serve different purposes:

| Purpose | Description | Example Models |
|---------|-------------|----------------|
| **Primary Model** | Main conversational AI | `deepseek-r1:32b`, `gpt-4`, `llama2:13b` |
| **Auxiliary Models** | Supporting models for ensemble | `gpt-3.5-turbo`, `mistral:7b` |
| **Retriever Models** | Embedding models for vector search | `nomic-embed-text`, `all-minilm` |

### Temperature Guidelines

| Temperature | Behavior | Use Case |
|-------------|----------|----------|
| `0.0 - 0.3` | Very focused, deterministic | Factual responses, classifications |
| `0.4 - 0.7` | Balanced creativity | General customer service |
| `0.8 - 1.2` | More creative | Marketing content, personalized messages |
| `1.3 - 2.0` | Highly creative | Creative writing, brainstorming |

### Thinking Mode

- **`is_thinking: true`**: Model uses reasoning/chain-of-thought
  - Better for complex problems
  - Slower response time
  - More accurate for multi-step reasoning

- **`is_thinking: false`**: Direct response mode
  - Faster responses
  - Good for simple queries
  - Lower computational cost

---

## Usage in Agents

Models are referenced by agents in the following ways:

```json
{
  "name": "Customer Support Agent",
  "model_id": 1,                    // Primary conversational model
  "first_auxiliary_model_id": 2,   // Optional: First supporting model
  "second_auxiliary_model_id": 3,  // Optional: Second supporting model
  "retriever_model_id": 4          // Required: Embedding model for search
}
```

### Model Relationships

- **Primary Model**: Used for main conversation responses
- **Auxiliary Models**: Used in ensemble voting for intent classification
- **Retriever Model**: Used for embedding generation and vector search

---

## Best Practices

### 1. Model Naming
- Use descriptive names that include version information
- Examples: `"deepseek-r1:32b-qwen-distill-q4_K_M"`, `"gpt-4-turbo"`, `"llama2:13b-chat"`

### 2. Temperature Settings
- Start with `0.7` for general use
- Lower for factual/classification tasks
- Higher for creative/personalized responses

### 3. Thinking Mode
- Enable for complex reasoning tasks
- Disable for simple, fast responses
- Consider performance vs accuracy trade-offs

### 4. Model Lifecycle
- Test models before assigning to production agents
- Monitor performance and adjust temperature as needed
- Keep backup models for high-availability scenarios

---

## Error Handling

All endpoints return standard HTTP status codes:

- **200 OK** - Successful operation
- **201 Created** - Model created successfully
- **400 Bad Request** - Invalid request data, duplicate name, or model in use
- **404 Not Found** - Model not found
- **422 Unprocessable Entity** - Validation errors
- **500 Internal Server Error** - Server error

### Error Response Format

```json
{
  "detail": "Error description"
}
```

---

## Security Considerations

- **Model Names**: Ensure model names match actual available models in your LLM server
- **Temperature Bounds**: Validate temperature values are within acceptable ranges
- **Usage Tracking**: Monitor which agents use which models for dependency management
- **Access Control**: Consider adding authentication for model management endpoints

---

## Integration Notes

- Models are referenced by ID throughout the system
- Changing model names requires careful coordination with dependent agents
- Vector collections are tied to specific embedding models
- Model deletion is protected by foreign key constraints

---

## Performance Tips

- **Caching**: Model configurations are cached during agent initialization
- **Batch Operations**: Use list endpoint for bulk model information retrieval
- **Monitoring**: Track model usage patterns for optimization opportunities
