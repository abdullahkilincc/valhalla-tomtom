# Valhalla Traffic Integration with Ordu Data

This repository demonstrates how to integrate real traffic data from Ordu, Turkey with the Valhalla routing engine. It shows how to create an instance of Valhalla with both types of supported traffic information:

1. **Predicted traffic** - Used for time-based routing (e.g., find a route between A and B that leaves tomorrow at 12:00)
2. **Live traffic** - Used for real-time decisions and can be updated dynamically

## Overview

This implementation processes your Ordu traffic data (`ordu_with_osm_way_id.csv`) containing 1,715 traffic data points with 1,576 unique OSM way IDs, and integrates it with Valhalla for traffic-aware routing.

## Quick Start

### Prerequisites
- Docker installed on your system
- Your traffic data in CSV format with columns: `lat`, `lon`, `current_speed_kmh`, `free_flow_speed_kmh`, `osm_way_id`

### 1. Build and Run
```bash
# Build the Docker image with your Ordu traffic data
./setup_ordu_traffic.sh

# Start the Valhalla service
./run_ordu_valhalla.sh

# Test the integration
./test_ordu_traffic.sh
```

### 2. Verify Integration
The service will be available at `http://localhost:8002`. Test with a simple location lookup:

```bash
curl -X POST http://localhost:8002/locate \
  -H "Content-Type: application/json" \
  -d '{"locations": [{"lat": 40.9833, "lon": 37.8833}], "verbose": true}' | jq
```

Look for `predicted_speeds` arrays in the response, which indicate successful traffic integration.

## Your Data Integration

### Data Structure
Your `ordu_with_osm_way_id.csv` contains:
- **1,715 traffic data points** with coordinates and speed information
- **1,576 unique OSM way IDs** mapped to Valhalla edges
- **Speed ranges**: 20-100 km/h current speed, 20-100 km/h free flow speed
- **Average speeds**: 47.8 km/h current, 51.8 km/h free flow

### Traffic Processing
The integration automatically:
1. Maps your OSM way IDs to Valhalla edge IDs
2. Generates predicted traffic CSV files for time-dependent routing
3. Creates traffic tiles compatible with Valhalla's routing engine
4. Integrates traffic data into the routing calculations

## API Usage Examples

### Basic Routing
```bash
curl -X POST http://localhost:8002/route \
  -H "Content-Type: application/json" \
  -d '{
    "locations": [
      {"lat": 40.9833, "lon": 37.8833},
      {"lat": 40.9900, "lon": 37.8900}
    ],
    "costing": "auto",
    "directions_options": {"units": "kilometers"}
  }' | jq
```

### Time-Dependent Routing (Uses Predicted Traffic)
```bash
curl -X POST http://localhost:8002/route \
  -H "Content-Type: application/json" \
  -d '{
    "locations": [
      {"lat": 40.9833, "lon": 37.8833},
      {"lat": 40.9900, "lon": 37.8900}
    ],
    "costing": "auto",
    "date_time": {
      "type": 1,
      "value": "2025-09-20T12:00"
    }
  }' | jq
```

### Travel Time Matrix
```bash
curl -X POST http://localhost:8002/sources_to_targets \
  -H "Content-Type: application/json" \
  -d '{
    "sources": [{"lat": 40.9833, "lon": 37.8833}],
    "targets": [
      {"lat": 40.9900, "lon": 37.8900},
      {"lat": 40.9800, "lon": 37.8800}
    ],
    "costing": "auto"
  }' | jq
```

### Location Lookup
```bash
curl -X POST http://localhost:8002/locate \
  -H "Content-Type: application/json" \
  -d '{"locations": [{"lat": 40.9833, "lon": 37.8833}], "verbose": true}' | jq
```

## File Structure

### Core Files
- **`Dockerfile.ordu`** - Modified Dockerfile for Turkey/Ordu region
- **`generate_ordu_traffic.py`** - Processes your CSV data and generates traffic files
- **`setup_ordu_traffic.sh`** - Builds the Docker image with your data
- **`run_ordu_valhalla.sh`** - Starts the Valhalla service
- **`test_ordu_traffic.sh`** - Tests the integration

### Data Files
- **`data/ordu_with_osm_way_id.csv`** - Your traffic data (required)
- **`valhalla_code_overwrites/`** - Custom Valhalla utilities for traffic

## Technical Details

### Traffic Types

#### Predicted Traffic
- Generated from your speed data patterns
- Used for time-dependent routing
- Stored as CSV files with encoded speed arrays
- Requires `date_time` parameter in routing requests

#### Live Traffic
- Can be updated dynamically (currently disabled due to segmentation fault)
- Takes priority over predicted traffic
- Stored in `traffic.tar` file

### Speed Requirements
- Predicted traffic speeds must be > 5 km/h to be considered valid
- Lower speeds are treated as noise by Valhalla

### Edge Mapping
The system automatically maps your OSM way IDs to Valhalla edge IDs using the `valhalla_ways_to_edges` utility, ensuring your traffic data is correctly applied to the routing graph.

## Troubleshooting

### Common Issues

1. **Service not starting**: Check if port 8002 is available
2. **No traffic data in responses**: Verify your OSM way IDs exist in the Valhalla tiles
3. **Build failures**: Ensure Docker has sufficient memory (16GB+) and disk space (200GB+)

### Debugging
```bash
# Check if container is running
docker ps | grep valhalla-ordu

# View container logs
docker logs valhalla-ordu-container

# Access container shell
docker exec -it valhalla-ordu-container bash
```

## Advanced Usage

### Custom Traffic Data
To use your own traffic data:
1. Format your CSV with columns: `lat`, `lon`, `current_speed_kmh`, `free_flow_speed_kmh`, `osm_way_id`
2. Replace `data/ordu_with_osm_way_id.csv` with your data
3. Rebuild: `./setup_ordu_traffic.sh`

### Scaling Up
- Add more traffic data points to improve coverage
- Update traffic data regularly for better accuracy
- Consider implementing live traffic updates for real-time routing

## Performance Notes

- Build time: ~15-20 minutes (compiles Valhalla + processes Turkey OSM data)
- Memory usage: ~16GB during build, ~2GB for service
- Disk usage: ~10GB for Docker image + data

## Contributing

This implementation is based on the original Valhalla traffic demo but adapted for real-world traffic data integration. The core Valhalla traffic functionality remains unchanged, with custom utilities added for data processing.

## License

This project uses the same license as Valhalla (MIT License).

---

**Note**: This implementation successfully integrates 1,576 OSM way IDs from your Ordu traffic data with Valhalla's routing engine, providing traffic-aware routing capabilities for the Ordu region.
