#!/bin/bash

# Ollama FastAPI Server Startup Script

echo "🚀 Starting Ollama FastAPI Server..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi

# Check if docker-compose is available
if ! command -v docker-compose &> /dev/null; then
    echo "❌ docker-compose is not installed. Please install it first."
    exit 1
fi

echo "📦 Building and starting containers..."
docker-compose up --build -d

echo "⏳ Waiting for services to start..."
sleep 10

echo "🔍 Checking service status..."
docker-compose ps

echo ""
echo "✅ Services are starting up!"
echo ""
echo "📋 Available endpoints:"
echo "  - API Server: http://localhost:8000"
echo "  - Health Check: http://localhost:8000/health"
echo "  - API Documentation: http://localhost:8000/docs"
echo ""
echo "🤖 Ollama Server: http://localhost:11434"
echo ""
echo "📝 To pull a model, run:"
echo "  python manage_models.py pull deepseek-r1:1.5b"
echo ""
echo "🧪 To test the API, run:"
echo "  python test_client.py"
echo ""
echo "📊 To view logs:"
echo "  docker-compose logs -f"
echo ""
echo "🛑 To stop services:"
echo "  docker-compose down"
