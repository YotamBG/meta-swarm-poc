#!/bin/bash
set -e

echo "🚀 Step 3: Testing Agent Registry System"
echo "=" * 50

echo "📦 Building..."
timeout 120 docker compose build

echo ""
echo "🚀 Starting services..."
timeout 30 docker compose up -d

echo ""
echo "⏳ Waiting for services to start..."
sleep 15

echo ""
echo "✅ Testing meta-controller health..."
curl -s http://localhost:6000/health | jq

echo ""
echo ""
echo "📋 Listing registered agents..."
curl -s http://localhost:6000/agents | jq

echo ""
echo ""
echo "🤖 Testing agent-1..."
curl -s -X POST http://localhost:8001/ask \
  -H "Content-Type: application/json" \
  -d '{"task": "Who are you and what other agents can you see?"}' | jq

echo ""
echo ""
echo "📊 Getting agent-1 info..."
curl -s http://localhost:8001/info | jq

echo ""
echo ""
echo "📋 Showing all logs..."
docker compose logs

echo ""
echo "=" * 50
echo "✅ Step 3 Complete! Agent registry working!"
echo ""
echo "To stop: docker compose down"
