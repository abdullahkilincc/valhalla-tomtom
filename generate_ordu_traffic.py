#!/usr/bin/env python3
"""
Generate Valhalla traffic data from Ordu CSV data
This script processes ordu_with_osm_way_id.csv to create both predicted and live traffic
"""

import pandas as pd
import numpy as np
import subprocess
import json
import os
import sys
from collections import defaultdict
import csv

class OrduTrafficGenerator:
    def __init__(self, csv_file, valhalla_config):
        self.csv_file = csv_file
        self.valhalla_config = valhalla_config
        self.df = None
        self.way_edges_mapping = {}
        
    def load_data(self):
        """Load and validate the Ordu traffic data"""
        print("Loading Ordu traffic data...")
        self.df = pd.read_csv(self.csv_file)
        
        # Validate required columns
        required_cols = ['lat', 'lon', 'current_speed_kmh', 'free_flow_speed_kmh', 'osm_way_id']
        missing_cols = [col for col in required_cols if col not in self.df.columns]
        if missing_cols:
            raise ValueError(f"Missing required columns: {missing_cols}")
        
        print(f"Loaded {len(self.df)} traffic data points")
        print(f"Unique OSM way IDs: {self.df['osm_way_id'].nunique()}")
        
        # Show speed statistics
        print(f"\nSpeed statistics:")
        print(f"Current speed - Min: {self.df['current_speed_kmh'].min()}, Max: {self.df['current_speed_kmh'].max()}, Mean: {self.df['current_speed_kmh'].mean():.1f}")
        print(f"Free flow speed - Min: {self.df['free_flow_speed_kmh'].min()}, Max: {self.df['free_flow_speed_kmh'].max()}, Mean: {self.df['free_flow_speed_kmh'].mean():.1f}")
        
    def load_way_edges_mapping(self, way_edges_file):
        """Load the OSM way to Valhalla edge mapping"""
        print(f"Loading way edges mapping from {way_edges_file}...")
        
        if not os.path.exists(way_edges_file):
            raise FileNotFoundError(f"Way edges file not found: {way_edges_file}")
        
        with open(way_edges_file, 'r') as f:
            for line in f:
                parts = line.strip().split(',')
                if len(parts) >= 2:
                    osm_way_id = parts[0]
                    # Parse edge data: [direction, edge_id, direction, edge_id, ...]
                    edges = parts[1:]
                    edge_ids = [edges[i] for i in range(len(edges)) if i % 2 == 1]
                    self.way_edges_mapping[osm_way_id] = edge_ids
                    # Also store as integer for compatibility
                    self.way_edges_mapping[int(osm_way_id)] = edge_ids
        
        print(f"Loaded mapping for {len(self.way_edges_mapping)} OSM ways")
        
    def generate_predicted_traffic(self, output_dir="traffic"):
        """Generate predicted traffic CSV files"""
        print("\n=== Generating Predicted Traffic ===")
        
        # Group data by OSM way ID
        way_groups = self.df.groupby('osm_way_id')
        
        # Create traffic directory structure
        os.makedirs(output_dir, exist_ok=True)
        
        predicted_files_created = 0
        
        for osm_way_id, group in way_groups:
            # Calculate average speeds for this way
            avg_current_speed = group['current_speed_kmh'].mean()
            avg_free_flow_speed = group['free_flow_speed_kmh'].mean()
            
            # Use current speed as predicted speed (you can modify this logic)
            predicted_speed = max(5, avg_current_speed)  # Valhalla requires > 5 km/h
            
            # Get edge IDs for this OSM way (try both string and int)
            edge_ids = self.way_edges_mapping.get(str(osm_way_id)) or self.way_edges_mapping.get(int(osm_way_id))
            if not edge_ids:
                print(f"Warning: No Valhalla edge mapping found for OSM way {osm_way_id}")
                continue
            
            # Generate predicted traffic data using Valhalla utility
            try:
                result = subprocess.run([
                    'valhalla_traffic_demo_utils', 
                    '--generate-predicted-traffic', 
                    str(predicted_speed)
                ], capture_output=True, text=True, check=True)
                
                traffic_encoded_values = result.stdout.strip()
                
                # Create CSV for each edge
                for edge_id in edge_ids:
                    try:
                        # Get tile ID for this edge
                        tile_result = subprocess.run([
                            'valhalla_traffic_demo_utils', 
                            '--get-tile-id', 
                            edge_id
                        ], capture_output=True, text=True, check=True)
                        
                        tile_id = tile_result.stdout.strip()
                        
                        # Get traffic directory for this edge
                        dir_result = subprocess.run([
                            'valhalla_traffic_demo_utils', 
                            '--get-traffic-dir', 
                            edge_id
                        ], capture_output=True, text=True, check=True)
                        
                        traffic_dir = dir_result.stdout.strip()
                        
                        # Create directory if it doesn't exist
                        full_dir = os.path.join(output_dir, os.path.dirname(traffic_dir))
                        os.makedirs(full_dir, exist_ok=True)
                        
                        # Write traffic CSV
                        csv_file = os.path.join(output_dir, traffic_dir)
                        with open(csv_file, 'w', newline='') as f:
                            writer = csv.writer(f)
                            writer.writerow([tile_id, avg_free_flow_speed, avg_current_speed, traffic_encoded_values])
                        
                        predicted_files_created += 1
                        
                    except subprocess.CalledProcessError as e:
                        print(f"Error processing edge {edge_id}: {e}")
                        continue
                        
            except subprocess.CalledProcessError as e:
                print(f"Error generating predicted traffic for way {osm_way_id}: {e}")
                continue
        
        print(f"Created {predicted_files_created} predicted traffic files")
        
    def generate_live_traffic_data(self):
        """Generate live traffic data summary"""
        print("\n=== Analyzing Live Traffic Data ===")
        
        # Group by OSM way and calculate statistics
        way_stats = self.df.groupby('osm_way_id').agg({
            'current_speed_kmh': ['mean', 'min', 'max', 'std'],
            'free_flow_speed_kmh': ['mean', 'min', 'max'],
            'lat': 'mean',
            'lon': 'mean'
        }).round(2)
        
        # Flatten column names
        way_stats.columns = ['_'.join(col).strip() for col in way_stats.columns]
        way_stats = way_stats.reset_index()
        
        # Save live traffic summary
        way_stats.to_csv('ordu_live_traffic_summary.csv', index=False)
        print(f"Live traffic summary saved to ordu_live_traffic_summary.csv")
        
        # Show some statistics
        print(f"\nLive traffic statistics:")
        print(f"Ways with traffic data: {len(way_stats)}")
        print(f"Average current speed: {way_stats['current_speed_kmh_mean'].mean():.1f} km/h")
        print(f"Average free flow speed: {way_stats['free_flow_speed_kmh_mean'].mean():.1f} km/h")
        
        return way_stats
    
    def create_traffic_update_script(self, way_stats):
        """Create a script to update live traffic with current speeds"""
        script_content = f'''#!/usr/bin/env python3
"""
Update live traffic with current Ordu speeds
"""

import subprocess
import sys
import json

def update_live_traffic(config_file, speed_kmh):
    """Update live traffic with given speed"""
    try:
        result = subprocess.run([
            'valhalla_traffic_demo_utils',
            '--config', config_file,
            '--update-live-traffic', str(speed_kmh)
        ], check=True, capture_output=True, text=True)
        
        print(f"Updated live traffic to {{speed_kmh}} km/h")
        print(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error updating live traffic: {{e}}")
        print(e.stderr)
        return False

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python update_ordu_live_traffic.py <config_file> <speed_kmh>")
        sys.exit(1)
    
    config_file = sys.argv[1]
    speed_kmh = int(sys.argv[2])
    
    success = update_live_traffic(config_file, speed_kmh)
    sys.exit(0 if success else 1)
'''
        
        with open('update_ordu_live_traffic.py', 'w') as f:
            f.write(script_content)
        
        os.chmod('update_ordu_live_traffic.py', 0o755)
        print("Created update_ordu_live_traffic.py script")
    
    def generate_dockerfile_modifications(self):
        """Generate modifications needed for the Dockerfile"""
        modifications = """
# Modifications needed for Ordu data:

1. Replace Andorra with Turkey region in Dockerfile:
   - Change the OSM data source from andorra-latest.osm.pbf to turkey-latest.osm.pbf
   - Update the bounding box to cover Ordu region

2. Update the traffic generation section:
   - Replace the hardcoded OSM way ID (173167308) with your OSM way IDs
   - Use the generated traffic files instead of the example

3. Example Dockerfile changes:
   RUN cd valhalla_tiles; wget --no-check-certificate https://download.geofabrik.de/europe/turkey-latest.osm.pbf -O turkey.osm.pbf
   RUN cd valhalla_tiles; valhalla_build_tiles -c valhalla.json turkey.osm.pbf
   
   # Copy your traffic data
   COPY ordu_with_osm_way_id.csv valhalla_tiles/
   COPY generate_ordu_traffic.py valhalla_tiles/
   RUN cd valhalla_tiles; python3 generate_ordu_traffic.py ordu_with_osm_way_id.csv
"""
        
        with open('DOCKERFILE_MODIFICATIONS.md', 'w') as f:
            f.write(modifications)
        
        print("Created DOCKERFILE_MODIFICATIONS.md with required changes")

def main():
    if len(sys.argv) != 3:
        print("Usage: python generate_ordu_traffic.py <csv_file> <way_edges_file>")
        print("Example: python generate_ordu_traffic.py ordu_with_osm_way_id.csv way_edges.txt")
        sys.exit(1)
    
    csv_file = sys.argv[1]
    way_edges_file = sys.argv[2]
    
    generator = OrduTrafficGenerator(csv_file, "valhalla.json")
    
    try:
        # Load data
        generator.load_data()
        
        # Load way edges mapping
        generator.load_way_edges_mapping(way_edges_file)
        
        # Generate predicted traffic
        generator.generate_predicted_traffic()
        
        # Generate live traffic analysis
        way_stats = generator.generate_live_traffic_data()
        
        # Create update script
        generator.create_traffic_update_script(way_stats)
        
        # Generate Dockerfile modifications
        generator.generate_dockerfile_modifications()
        
        print("\n=== Summary ===")
        print("✓ Predicted traffic files generated")
        print("✓ Live traffic analysis completed")
        print("✓ Update script created")
        print("✓ Dockerfile modifications documented")
        print("\nNext steps:")
        print("1. Build Valhalla with Turkey OSM data")
        print("2. Generate way_edges.txt mapping")
        print("3. Run this script to generate traffic data")
        print("4. Add traffic data to Valhalla tiles")
        
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
