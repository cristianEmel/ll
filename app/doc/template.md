# API Documentation

## Template Endpoints

The Template API allows you to manage conversation templates that define how the AI assistant responds to different types of customer inquiries.

### Base URL
```
http://localhost:8003/template
```

---

## Endpoints Overview

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/template` | Create a new template |
| GET | `/template` | List all templates with pagination |
| PUT | `/template/action/{action}` | Update a template by action name |

---

## 1. Create Template

**Endpoint:** `POST /template`

**Description:** Creates a new conversation template for a specific action. Each action can only have one template (unique constraint).

### Request Body

```json
{
  "action": "string",
  "template": "string"
}
```

#### Fields:
- **`action`** (string, required): Unique identifier for the template action
  - Valid values: `"saldo"`, `"boletasimpagas"`, `"ultimaboleta"`, `"cambiarplan"`, `"nuevoservicio"`, `"fin"`, `"inicio"`, `"otro"`
- **`template`** (string, required): The template content with placeholders for variables

### Response

**Status Code:** `201 Created`

```json
{
  "id": 1,
  "action": "saldo",
  "template": "Eres un asistente especializado en consultas de saldo...",
  "created_at": "2025-09-25T10:30:00Z",
  "updated_at": "2025-09-25T10:30:00Z"
}
```

### Error Responses

**Status Code:** `400 Bad Request`
```json
{
  "detail": "Template with action 'saldo' already exists"
}
```

### Example Request

```bash
curl -X POST "http://localhost:8003/template" \
  -H "Content-Type: application/json" \
  -d '{
    "action": "saldo",
    "template": "Eres un asistente de servicio al cliente especializado en consultas de saldo.\n\nCliente: {customer_name}\nServicio ID: {service_id}\n\nInstrucciones:\n- Consulta el saldo del cliente de manera amigable\n- Proporciona información clara sobre el estado de la cuenta"
  }'
```

---

## 2. List Templates

**Endpoint:** `GET /template`

**Description:** Retrieves a paginated list of all available templates.

### Query Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `skip` | integer | 0 | Number of records to skip |
| `limit` | integer | 100 | Maximum number of records to return |

### Response

**Status Code:** `200 OK`

```json
{
  "templates": [
    {
      "id": 1,
      "action": "saldo",
      "template": "Eres un asistente especializado...",
      "created_at": "2025-09-25T10:30:00Z",
      "updated_at": "2025-09-25T10:30:00Z"
    },
    {
      "id": 2,
      "action": "boletasimpagas",
      "template": "Eres un asistente especializado...",
      "created_at": "2025-09-25T10:31:00Z",
      "updated_at": "2025-09-25T10:31:00Z"
    }
  ],
  "total": 8
}
```

### Example Request

```bash
# Get first 10 templates
curl "http://localhost:8003/template?skip=0&limit=10"

# Get all templates (default pagination)
curl "http://localhost:8003/template"
```

---

## 3. Update Template by Action

**Endpoint:** `PUT /template/action/{action}`

**Description:** Updates an existing template identified by its action name. Only the template content can be updated; the action name cannot be changed.

### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `action` | string | The action name of the template to update |

### Request Body

```json
{
  "template": "string"
}
```

#### Fields:
- **`template`** (string, required): The new template content

### Response

**Status Code:** `200 OK`

```json
{
  "id": 1,
  "action": "saldo",
  "template": "Updated template content...",
  "created_at": "2025-09-25T10:30:00Z",
  "updated_at": "2025-09-25T11:45:00Z"
}
```

### Error Responses

**Status Code:** `404 Not Found`
```json
{
  "detail": "Template with action 'nonexistent' not found"
}
```

### Example Request

```bash
curl -X PUT "http://localhost:8003/template/action/saldo" \
  -H "Content-Type: application/json" \
  -d '{
    "template": "Eres un asistente de servicio al cliente actualizado...\n\nNuevas instrucciones:\n- Responde de manera más personalizada\n- Incluye opciones de pago"
  }'
```

---

## Template Variables

When creating templates, you can use the following variables that will be automatically replaced:

### Customer Variables
- `{customer_id}` - Customer ID
- `{customer_name}` - Customer full name
- `{customer_email}` - Customer email address
- `{customer_phone}` - Customer phone number
- `{customer_address}` - Customer address

### Agent Variables
- `{agent_name}` - Agent name
- `{agent_sex}` - Agent gender (male/female)
- `{agent_pais}` - Agent country

### Context Variables
- `{service_id}` - Service identifier
- `{conversation_history}` - Previous conversation messages
- `{current_message}` - Current customer message
- `{channel}` - Communication channel (whatsapp/email)
- `{extra_data}` - Additional data specific to the action

### Example Template with Variables

```text
Eres un asistente de servicio al cliente especializado.

Datos del cliente:
    Cliente: {customer_name}
    Email: {customer_email}
    Servicio ID: {service_id}

Instrucciones:
- Tu nombre es {agent_name}
- Responde en estilo {agent_pais}
- Canal de comunicación: {channel}

Historial: {conversation_history}
Mensaje actual: {current_message}

Responde de manera profesional y empática.
```

---

## Action Types

The following action types are supported:

| Action | Description | Purpose |
|--------|-------------|---------|
| `inicio` | Initial greeting | Welcome message when conversation starts |
| `saldo` | Balance inquiry | Handle balance/account status questions |
| `boletasimpagas` | Unpaid bills | Show unpaid invoices and payment options |
| `ultimaboleta` | Last bill | Send latest bill/invoice |
| `cambiarplan` | Change plan | Handle plan change requests |
| `nuevoservicio` | New service | Handle new service requests |
| `fin` | End conversation | Closing/farewell messages |
| `otro` | Other inquiries | General/unclassified requests |

---

## Error Handling

All endpoints return standard HTTP status codes:

- **200 OK** - Successful operation
- **201 Created** - Resource created successfully
- **400 Bad Request** - Invalid request data or duplicate action
- **404 Not Found** - Template not found
- **422 Unprocessable Entity** - Validation errors
- **500 Internal Server Error** - Server error

### Error Response Format

```json
{
  "detail": "Error description"
}
```

---

## Notes

- **Unique Actions**: Each action can only have one template
- **Template Variables**: Use the predefined variables for dynamic content
- **Pagination**: List endpoint supports pagination for large datasets
- **Case Sensitive**: Action names are case-sensitive
- **Content Length**: No specific limit on template content length

---

## Authentication

Currently, no authentication is required for these endpoints. In production, consider adding proper authentication and authorization.
