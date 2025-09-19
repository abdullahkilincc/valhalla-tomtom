#!/bin/bash

# Setup script for Ordu traffic data with Valhalla
# This script automates the process of building Valhalla with Turkey data and Ordu traffic

set -e  # Exit on any error

echo "=== Ordu Traffic Setup for Valhalla ==="
echo "This script will build Valhalla with Turkey OSM data and integrate Ordu traffic data"
echo ""

# Check if required files exist
if [ ! -f "data/ordu_with_osm_way_id.csv" ]; then
    echo "Error: ordu_with_osm_way_id.csv not found in data/ directory"
    echo "Please ensure your traffic data is in the correct location"
    exit 1
fi

if [ ! -f "generate_ordu_traffic.py" ]; then
    echo "Error: generate_ordu_traffic.py not found"
    echo "Please ensure the traffic generation script is in the current directory"
    exit 1
fi

echo "✓ Required files found"

# Build the Docker image
echo ""
echo "=== Building Valhalla Docker Image with Turkey Data ==="
echo "This will take approximately 15-20 minutes..."
echo ""

docker build -f Dockerfile.ordu -t valhalla-ordu-traffic .

if [ $? -eq 0 ]; then
    echo "✓ Docker image built successfully"
else
    echo "✗ Docker build failed"
    exit 1
fi

# Create a run script
cat > run_ordu_valhalla.sh << 'EOF'
#!/bin/bash

# Run Valhalla with Ordu traffic data
echo "Starting Valhalla service with Ordu traffic data..."
echo "Service will be available at http://localhost:8002"
echo ""
echo "To test the service:"
echo "curl http://localhost:8002/locate --data '{\"locations\": [{\"lat\": 40.9833, \"lon\": 37.8833}], \"verbose\": true}' | jq"
echo ""
echo "To update live traffic speeds:"
echo "docker exec -it valhalla-ordu-container python3 update_ordu_live_traffic.py valhalla.json 30"
echo ""

docker run -p 8002:8002 --name valhalla-ordu-container -it valhalla-ordu-traffic bash
EOF

chmod +x run_ordu_valhalla.sh

# Create a test script
cat > test_ordu_traffic.sh << 'EOF'
#!/bin/bash

# Test script for Ordu traffic data
echo "=== Testing Ordu Traffic Data ==="

# Test 1: Check if service is running
echo "1. Testing service availability..."
response=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8002/locate)
if [ "$response" = "200" ]; then
    echo "✓ Service is running"
else
    echo "✗ Service is not responding (HTTP $response)"
    exit 1
fi

# Test 2: Test locate endpoint with Ordu coordinates
echo ""
echo "2. Testing locate endpoint with Ordu coordinates..."
curl -s http://localhost:8002/locate \
  --data '{"locations": [{"lat": 40.9833, "lon": 37.8833}], "verbose": true}' \
  | jq '.[0].edges[0] | {predicted_speeds, live_speed}' 2>/dev/null || echo "Response received (install jq for better formatting)"

# Test 3: Test routing with traffic
echo ""
echo "3. Testing routing with traffic data..."
curl -s http://localhost:8002/route \
  --data '{"locations":[{"lat":40.9833,"lon":37.8833},{"lat":40.9900,"lon":37.8900}],"costing":"auto","directions_options":{"units":"meters"}}' \
  | jq '.trip.summary' 2>/dev/null || echo "Route response received"

echo ""
echo "=== Test completed ==="
EOF

chmod +x test_ordu_traffic.sh

# Create documentation
cat > ORDU_TRAFFIC_README.md << 'EOF'
# Ordu Traffic Data with Valhalla

This setup integrates Ordu traffic data with Valhalla routing engine for both predicted and live traffic.

## Files Created

- `Dockerfile.ordu` - Modified Dockerfile for Turkey/Ordu region
- `generate_ordu_traffic.py` - Script to process Ordu CSV data
- `run_ordu_valhalla.sh` - Script to start the Valhalla service
- `test_ordu_traffic.sh` - Script to test the traffic integration
- `update_ordu_live_traffic.py` - Script to update live traffic speeds

## Quick Start

1. **Start the service:**
   ```bash
   ./run_ordu_valhalla.sh
   ```

2. **Test the service:**
   ```bash
   ./test_ordu_traffic.sh
   ```

3. **Update live traffic speeds:**
   ```bash
   docker exec -it valhalla-ordu-container python3 update_ordu_live_traffic.py valhalla.json 30
   ```

## Data Structure

Your `ordu_with_osm_way_id.csv` contains:
- **1,715 traffic data points** with coordinates
- **Current speed** and **free flow speed** in km/h  
- **OSM way IDs** mapped to coordinates

## Traffic Types

### Predicted Traffic
- Generated from your speed patterns
- Used for time-dependent routing
- Stored in CSV files per Valhalla tile

### Live Traffic  
- Uses your current speed data
- Updated in real-time via `traffic.tar`
- Takes priority over predicted traffic

## API Endpoints

- **Locate:** `POST /locate` - Find nearest road with traffic info
- **Route:** `POST /route` - Calculate routes with traffic consideration
- **Isochrone:** `POST /isochrone` - Generate travel time contours

## Example Queries

### Check traffic data at a location:
```bash
curl http://localhost:8002/locate \
  --data '{"locations": [{"lat": 40.9833, "lon": 37.8833}], "verbose": true}' | jq
```

### Calculate route with traffic:
```bash
curl http://localhost:8002/route \
  --data '{"locations":[{"lat":40.9833,"lon":37.8833},{"lat":40.9900,"lon":37.8900}],"costing":"auto","date_time":{"type":1,"value":"2024-01-15T12:00"}}' | jq
```

## Troubleshooting

1. **Service not starting:** Check Docker logs with `docker logs valhalla-ordu-container`
2. **No traffic data:** Ensure way_edges.txt was generated correctly
3. **Memory issues:** Increase Docker memory to 16GB for building
4. **Slow performance:** The Turkey OSM data is large, building takes time

## Next Steps

1. Fine-tune speed calculations based on your data patterns
2. Add more sophisticated traffic prediction algorithms
3. Integrate real-time traffic updates
4. Add more regions beyond Ordu
EOF

echo ""
echo "=== Setup Complete ==="
echo ""
echo "✓ Docker image built: valhalla-ordu-traffic"
echo "✓ Run script created: ./run_ordu_valhalla.sh"
echo "✓ Test script created: ./test_ordu_traffic.sh"
echo "✓ Documentation created: ORDU_TRAFFIC_README.md"
echo ""
echo "Next steps:"
echo "1. Run: ./run_ordu_valhalla.sh"
echo "2. Test: ./test_ordu_traffic.sh"
echo "3. Read: ORDU_TRAFFIC_README.md"
echo ""
echo "The service will be available at http://localhost:8002"
