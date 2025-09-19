#!/usr/bin/env python3
"""
Simple and efficient OSM way finder for ordu.csv coordinates.
Optimized for speed and simplicity.
"""

import pandas as pd
import requests
import json
import time
from typing import List, Dict, Tuple

def find_osm_ways_simple(csv_file: str, output_file: str = "osm_ways_found.json"):
    """
    Simple function to find OSM ways for coordinates in CSV file.
    
    Args:
        csv_file: Path to CSV file with lat, lon columns
        output_file: Path to save results
    """
    print("Loading coordinates from CSV...")
    
    # Load data
    df = pd.read_csv(csv_file)
    coordinates = [(row['lat'], row['lon']) for _, row in df.iterrows()]
    
    print(f"Found {len(coordinates)} coordinates")
    
    # Calculate bounding box
    lats = [coord[0] for coord in coordinates]
    lons = [coord[1] for coord in coordinates]
    
    min_lat = min(lats) - 0.01  # ~1km buffer
    max_lat = max(lats) + 0.01
    min_lon = min(lons) - 0.01
    max_lon = max(lons) + 0.01
    
    print(f"Bounding box: {min_lat:.4f}, {min_lon:.4f} to {max_lat:.4f}, {max_lon:.4f}")
    
    # Create Overpass query
    query = f"""
    [out:json][timeout:300];
    (
      way["highway"]({min_lat},{min_lon},{max_lat},{max_lon});
    );
    out geom;
    """
    
    print("Querying Overpass API...")
    
    # Execute query
    try:
        response = requests.post(
            "https://overpass-api.de/api/interpreter",
            data={'data': query},
            timeout=300
        )
        response.raise_for_status()
        
        result = response.json()
        
        if 'elements' in result:
            ways = [elem for elem in result['elements'] if elem['type'] == 'way']
            print(f"Found {len(ways)} OSM ways")
            
            # Save results
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(ways, f, indent=2, ensure_ascii=False)
            
            print(f"Results saved to {output_file}")
            
            # Print summary
            way_types = {}
            for way in ways:
                highway = way.get('tags', {}).get('highway', 'unknown')
                way_types[highway] = way_types.get(highway, 0) + 1
            
            print("\nWay types found:")
            for way_type, count in sorted(way_types.items()):
                print(f"  {way_type}: {count}")
                
        else:
            print("No ways found")
            
    except Exception as e:
        print(f"Error: {e}")


def find_osm_ways_detailed(csv_file: str, output_file: str = "osm_ways_detailed.json"):
    """
    More detailed OSM way finder with additional road information.
    """
    print("Loading coordinates from CSV...")
    
    # Load data
    df = pd.read_csv(csv_file)
    coordinates = [(row['lat'], row['lon']) for _, row in df.iterrows()]
    
    print(f"Found {len(coordinates)} coordinates")
    
    # Calculate bounding box
    lats = [coord[0] for coord in coordinates]
    lons = [coord[1] for coord in coordinates]
    
    min_lat = min(lats) - 0.01
    max_lat = max(lats) + 0.01
    min_lon = min(lons) - 0.01
    max_lon = max(lons) + 0.01
    
    # More comprehensive query
    query = f"""
    [out:json][timeout:300];
    (
      way["highway"]({min_lat},{min_lon},{max_lat},{max_lon});
      relation["type"="route"]["route"~"^(bus|trolleybus|minibus|share_taxi)$"]({min_lat},{min_lon},{max_lat},{max_lon});
    );
    out geom;
    """
    
    print("Querying Overpass API for detailed road information...")
    
    try:
        response = requests.post(
            "https://overpass-api.de/api/interpreter",
            data={'data': query},
            timeout=300
        )
        response.raise_for_status()
        
        result = response.json()
        
        if 'elements' in result:
            ways = [elem for elem in result['elements'] if elem['type'] == 'way']
            relations = [elem for elem in result['elements'] if elem['type'] == 'relation']
            
            print(f"Found {len(ways)} OSM ways and {len(relations)} route relations")
            
            # Combine results
            all_data = {
                'ways': ways,
                'relations': relations,
                'metadata': {
                    'total_coordinates': len(coordinates),
                    'bounding_box': {
                        'min_lat': min_lat,
                        'max_lat': max_lat,
                        'min_lon': min_lon,
                        'max_lon': max_lon
                    },
                    'query_timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
                }
            }
            
            # Save results
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(all_data, f, indent=2, ensure_ascii=False)
            
            print(f"Detailed results saved to {output_file}")
            
            # Print detailed summary
            way_types = {}
            for way in ways:
                highway = way.get('tags', {}).get('highway', 'unknown')
                way_types[highway] = way_types.get(highway, 0) + 1
            
            print("\nHighway types found:")
            for way_type, count in sorted(way_types.items()):
                print(f"  {way_type}: {count}")
                
            # Show some example way details
            if ways:
                print(f"\nExample way details:")
                example_way = ways[0]
                print(f"  Way ID: {example_way['id']}")
                print(f"  Highway type: {example_way.get('tags', {}).get('highway', 'N/A')}")
                print(f"  Name: {example_way.get('tags', {}).get('name', 'N/A')}")
                print(f"  Nodes: {len(example_way.get('geometry', []))}")
                
        else:
            print("No ways found")
            
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    # Simple version
    print("=== Simple OSM Way Finder ===")
    find_osm_ways_simple("ordu.csv", "osm_ways_simple.json")
    
    print("\n" + "="*50 + "\n")
    
    # Detailed version
    print("=== Detailed OSM Way Finder ===")
    find_osm_ways_detailed("ordu.csv", "osm_ways_detailed.json")
