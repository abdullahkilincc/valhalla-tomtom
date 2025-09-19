#!/usr/bin/env python3
"""
Quick OSM Way Finder - Run this to find OSM ways for ordu.csv
"""

import pandas as pd
import requests
import json
import time
import numpy as np
from scipy.spatial.distance import cdist

def main():
    print("=== OSM Way Finder for Ordu Coordinates ===")
    
    # Load data
    print("Loading coordinates from ordu.csv...")
    df = pd.read_csv('ordu.csv')
    coordinates = [(row['lat'], row['lon']) for _, row in df.iterrows()]
    print(f"Loaded {len(coordinates)} coordinates")
    
    # Calculate bounding box
    lats = [coord[0] for coord in coordinates]
    lons = [coord[1] for coord in coordinates]
    
    min_lat = min(lats) - 0.01  # ~1km buffer
    max_lat = max(lats) + 0.01
    min_lon = min(lons) - 0.01
    max_lon = max(lons) + 0.01
    
    print(f"Bounding box: {min_lat:.4f}, {min_lon:.4f} to {max_lat:.4f}, {max_lon:.4f}")
    
    # Create query
    query = f"""
    [out:json][timeout:300];
    (
      way["highway"]({min_lat},{min_lon},{max_lat},{max_lon});
    );
    out geom;
    """
    
    # Execute query
    print("Querying Overpass API...")
    print("This may take a few minutes...")
    
    try:
        response = requests.post(
            "https://overpass-api.de/api/interpreter",
            data={'data': query},
            timeout=300
        )
        response.raise_for_status()
        
        result = response.json()
        print("✓ Query successful!")
        
        # Process results
        if 'elements' in result:
            ways = [elem for elem in result['elements'] if elem['type'] == 'way']
            print(f"✓ Found {len(ways)} OSM ways")
            
            # Analyze way types
            way_types = {}
            for way in ways:
                highway = way.get('tags', {}).get('highway', 'unknown')
                way_types[highway] = way_types.get(highway, 0) + 1
            
            print("\nHighway types found:")
            for way_type, count in sorted(way_types.items()):
                print(f"  {way_type}: {count}")
            
            # Save results
            output_data = {
                'ways': ways,
                'metadata': {
                    'total_coordinates': len(coordinates),
                    'total_ways_found': len(ways),
                    'bounding_box': {
                        'min_lat': min_lat,
                        'max_lat': max_lat,
                        'min_lon': min_lon,
                        'max_lon': max_lon
                    },
                    'query_timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
                }
            }
            
            with open('osm_ways_ordu.json', 'w', encoding='utf-8') as f:
                json.dump(output_data, f, indent=2, ensure_ascii=False)
            
            print(f"\n✓ Results saved to osm_ways_ordu.json")
            
            # Create summary CSV
            way_data = []
            for way in ways:
                tags = way.get('tags', {})
                way_data.append({
                    'id': way['id'],
                    'highway': tags.get('highway', 'N/A'),
                    'name': tags.get('name', 'N/A'),
                    'surface': tags.get('surface', 'N/A'),
                    'maxspeed': tags.get('maxspeed', 'N/A'),
                    'oneway': tags.get('oneway', 'N/A'),
                    'lanes': tags.get('lanes', 'N/A'),
                    'geometry_points': len(way.get('geometry', []))
                })
            
            ways_df = pd.DataFrame(way_data)
            ways_df.to_csv('osm_ways_summary.csv', index=False)
            print(f"✓ Summary saved to osm_ways_summary.csv")
            
            # Generate simple CSV with OSM way IDs
            print(f"\n=== Generating Simple CSV with OSM Way IDs ===")
            
            # Extract way centroids for matching
            way_centroids = []
            way_ids = []
            
            for way in ways:
                if 'geometry' in way and way['geometry']:
                    lats = [point['lat'] for point in way['geometry']]
                    lons = [point['lon'] for point in way['geometry']]
                    way_centroids.append([np.mean(lats), np.mean(lons)])
                    way_ids.append(way['id'])
            
            if way_centroids:
                way_centroids = np.array(way_centroids)
                print(f"Extracted {len(way_centroids)} way centroids")
                
                # Find nearest way for each coordinate
                coords = df[['lat', 'lon']].values
                distances = cdist(coords, way_centroids, metric='euclidean')
                nearest_indices = np.argmin(distances, axis=1)
                
                # Add OSM way ID to original data
                result_df = df.copy()
                result_df['osm_way_id'] = [way_ids[i] for i in nearest_indices]
                
                # Save simple result
                result_df.to_csv('ordu_with_osm_way_id.csv', index=False)
                print(f"✓ Simple CSV saved to ordu_with_osm_way_id.csv")
                
                # Show sample
                print(f"\nSample result:")
                print(result_df[['lat', 'lon', 'current_speed_kmh', 'free_flow_speed_kmh', 'osm_way_id']].head())
            else:
                print("No way centroids found for matching")
            
            print(f"\n=== Summary ===")
            print(f"Coordinates processed: {len(coordinates)}")
            print(f"OSM ways found: {len(ways)}")
            print(f"Files created:")
            print(f"  - osm_ways_ordu.json (full data)")
            print(f"  - osm_ways_summary.csv (summary table)")
            print(f"  - ordu_with_osm_way_id.csv (simple version)")
            
        else:
            print("✗ No ways found in the response")
            
    except Exception as e:
        print(f"✗ Error: {e}")

if __name__ == "__main__":
    main()
