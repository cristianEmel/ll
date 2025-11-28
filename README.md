# Ollama FastAPI Server

A Docker-based project that combines a FastAPI application with an Ollama container to provide a REST API for interacting with language models.

## Project Structure

```
project/
├── app/
│   ├── __init__.py
│   └── main.py          # FastAPI application
├── Dockerfile           # FastAPI app container
├── docker-compose.yml   # Multi-container setup
├── requirements.txt     # Python dependencies
└── README.md          # This file
```

## Features

- **FastAPI Server**: REST API for interacting with Ollama models
- **Ollama Container**: Runs the latest Ollama server with model management
- **Docker Compose**: Easy setup and orchestration
- **Model Integration**: Uses LangChain for seamless Ollama integration

## Quick Start

### Prerequisites

- Docker
- Docker Compose

### Setup

1. **Clone and navigate to the project directory:**
   ```bash
   cd project
   ```

2. **Start the services:**
   ```bash
   docker-compose up --build
   ```

3. **Pull a model (optional):**
   ```bash
   # In a separate terminal, pull a model to the Ollama container
   docker exec -it project-ollama-1 ollama pull deepseek-r1:1.5b
   ```

### Usage

#### API Endpoints

- **GET** `/` - Health check
- **GET** `/health` - Detailed health status
- **POST** `/chat` - Send messages to models
- **GET** `/models` - List available models

#### Example API Usage

```bash
# Health check
curl http://localhost:8000/health

# Chat with a model
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What is the capital of France?",
    "model": "deepseek-r1:1.5b",
    "temperature": 0.7
  }'
```

#### Python Client Example

```python
import requests

# Chat with the model
response = requests.post(
    "http://localhost:8000/chat",
    json={
        "message": "Explain quantum computing in simple terms",
        "model": "deepseek-r1:1.5b",
        "temperature": 0.7
    }
)

print(response.json())
```

## Configuration

### Environment Variables

- `LLM_BASE_URL`: URL of the Ollama server (default: `http://ollama:11434`)

### Available Models

The system works with any model available in Ollama. Popular models include:

- `deepseek-r1:1.5b`
- `llama2:7b`
- `mistral:7b`
- `codellama:7b`

To use a different model, first pull it:

```bash
docker exec -it project-ollama-1 ollama pull <model-name>
```

## Development

### Local Development

For local development without Docker:

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Start Ollama locally:
   ```bash
   ollama serve
   ```

3. Run the FastAPI app:
   ```bash
   uvicorn app.main:app --reload
   ```

### Adding New Endpoints

Edit `app/main.py` to add new API endpoints. The FastAPI app automatically reloads when using the development setup.

## Troubleshooting

### Common Issues

1. **Ollama container not starting**: Check if port 11434 is available
2. **Model not found**: Pull the model first using `docker exec -it project-ollama-1 ollama pull <model>`
3. **API connection errors**: Ensure both containers are running with `docker-compose ps`

### Logs

View logs for specific services:

```bash
# FastAPI logs
docker-compose logs api

# Ollama logs
docker-compose logs ollama
```

## Production Deployment

For production deployment:

1. Use a reverse proxy (nginx)
2. Implement proper authentication
3. Add rate limiting
4. Use environment-specific configurations
5. Consider using Docker Swarm or Kubernetes for orchestration

## License

This project is open source and available under the MIT License.
