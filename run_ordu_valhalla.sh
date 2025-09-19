#!/bin/bash

# Launch Valhalla service with Ordu traffic data
# This script starts the Valhalla routing service with your Ordu traffic integration

set -e

echo "=== Starting Valhalla Service with Ordu Traffic ==="
echo ""

# Check if Docker image exists
if ! docker image inspect valhalla-ordu-traffic >/dev/null 2>&1; then
    echo "Error: Docker image 'valhalla-ordu-traffic' not found"
    echo "Please run ./setup_ordu_traffic.sh first to build the image"
    exit 1
fi

echo "✓ Docker image found"

# Check if container is already running
if docker ps | grep -q valhalla-ordu-container; then
    echo "Valhalla container is already running. Stopping it first..."
    docker stop valhalla-ordu-container
    docker rm valhalla-ordu-container
fi

echo "Starting Valhalla service..."
echo "Service will be available at: http://localhost:8002"
echo "Press Ctrl+C to stop the service"
echo ""

# Run the container
docker run -d \
    --name valhalla-ordu-container \
    -p 8002:8002 \
    valhalla-ordu-traffic \
    valhalla_service /valhalla_tiles/valhalla.json

echo "✓ Valhalla service started successfully!"
echo ""
echo "You can now test the service with:"
echo "  ./test_ordu_traffic.sh"
echo ""
echo "Or make requests directly:"
echo "  curl 'http://localhost:8002/route' -H 'Content-Type: application/json' -d '{\"locations\":[{\"lat\":40.9833,\"lon\":37.8833},{\"lat\":40.9833,\"lon\":37.8833}],\"costing\":\"auto\",\"directions_options\":{\"units\":\"kilometers\"}}'"
echo ""
echo "To stop the service:"
echo "  docker stop valhalla-ordu-container"