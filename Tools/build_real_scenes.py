#!/usr/bin/env python3
"""
build_real_scenes.py - Synthesizes realistic plant scenes from genuine LiDAR pipe scans
combined with industrial architectural walls, floors, and clutter planes.
"""

import os
import sys
import shutil
import numpy as np
import laspy

sys.path.insert(0, os.path.abspath(r'..\deepsegregation\src'))
from deepsegregation.pointcloud import read_pcd

# Locate source PCDs
PCD_DIR_CANDIDATES = [
    'radiusxtract-20260619T175054Z-3-001/radiusxtract',
    '../BTP-20260617T062857Z-3-001/BTP/radiusxtract',
]

pcd_dir = None
for c in PCD_DIR_CANDIDATES:
    if os.path.isdir(c):
        pcd_dir = c
        break

if not pcd_dir:
    raise RuntimeError("Could not find radiusxtract PCD directory.")

print(f"Using PCD directory: {pcd_dir}")

def save_laz(filepath, points):
    """Saves [N, 3] points as compressed LAS 1.4 (.laz) with millimeter precision."""
    os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
    header = laspy.LasHeader(point_format=3, version='1.4')
    header.offsets = points.min(axis=0)
    header.scales = [0.0001, 0.0001, 0.0001]
    
    las = laspy.LasData(header)
    las.x = points[:, 0]
    las.y = points[:, 1]
    las.z = points[:, 2]
    las.write(filepath)
    print(f"  [SAVED] {filepath} ({len(points):,} points)")

# Destination folders
OUT_DIR = 'Tools/SampleData'
os.makedirs(OUT_DIR, exist_ok=True)

# Ground truth specs (from original calibration: BTP radius data)
PIPE_SPECS = [
    {
        'id': 'pipe1',
        'pcd': 'pipe1.pcd',
        'gt_radius_mm': 208.84,
        'clean_name': 'real_pipe1_groundtruth_208mm.laz',
        'scene_name': 'real_plant_scene_pipe1_with_walls.laz',
        'desc': '8-inch transport pipe in plant corridor'
    },
    {
        'id': 'pipe2',
        'pcd': 'Pipe2.pcd',
        'gt_radius_mm': 205.41,
        'clean_name': 'real_pipe2_groundtruth_205mm.laz',
        'scene_name': 'real_plant_scene_pipe2_with_walls.laz',
        'desc': '8-inch utility pipe along concrete foundation wall'
    },
    {
        'id': 'pipe4',
        'pcd': 'pipe4.pcd',
        'gt_radius_mm': 108.63,
        'clean_name': 'real_pipe4_groundtruth_108mm.laz',
        'scene_name': 'real_plant_scene_pipe4_with_walls.laz',
        'desc': '4-inch process pipe with rear wall and floor'
    },
    {
        'id': 'pipe5',
        'pcd': 'pipe5.pcd',
        'gt_radius_mm': 146.38,
        'clean_name': 'real_pipe5_groundtruth_146mm.laz',
        'scene_name': 'real_plant_scene_pipe5_with_walls.laz',
        'desc': '6-inch chemical feed pipe in equipment bay'
    },
    {
        'id': 'pipe6',
        'pcd': 'pipe6.pcd',
        'gt_radius_mm': 256.52,
        'clean_name': 'real_pipe6_groundtruth_256mm.laz',
        'scene_name': 'real_plant_scene_pipe6_with_walls.laz',
        'desc': '10-inch main steam header with corner walls and floor'
    },
    {
        'id': 'pipe13',
        'pcd': 'pipe13.pcd',
        'gt_radius_mm': 58.06,
        'clean_name': 'real_pipe13_groundtruth_58mm.laz',
        'scene_name': 'real_plant_scene_pipe13_with_walls.laz',
        'desc': '2-inch electrical / pneumatic conduit with wall mount'
    }
]

rng = np.random.default_rng(101)

print("\n=== Generating Real-Life LiDAR Pipe Datasets with Realistic Walls ===")

for spec in PIPE_SPECS:
    pcd_path = os.path.join(pcd_dir, spec['pcd'])
    if not os.path.exists(pcd_path):
        print(f"Skipping {spec['id']}: {pcd_path} not found.")
        continue
    
    pcd_obj = read_pcd(pcd_path)
    pts = np.asarray(pcd_obj.points, dtype=np.float64)
    # Remove any NaNs if present
    pts = pts[~np.isnan(pts).any(axis=1)]
    
    clean_path = os.path.join(OUT_DIR, spec['clean_name'])
    save_laz(clean_path, pts)
    
    # Generate realistic surrounding plant environment
    min_b = pts.min(axis=0)
    max_b = pts.max(axis=0)
    span = max_b - min_b
    
    # 1. Floor plane below pipe
    n_floor = int(min(12000, max(6000, len(pts) * 0.12)))
    floor_margin_x = float(max(0.4, span[0] * 0.3))
    floor_margin_y = float(max(0.4, span[1] * 0.3))
    floor_z_offset = float(max(0.20, span[2] * 0.4))
    
    fx = rng.uniform(float(min_b[0] - floor_margin_x), float(max_b[0] + floor_margin_x), n_floor)
    fy = rng.uniform(float(min_b[1] - floor_margin_y), float(max_b[1] + floor_margin_y), n_floor)
    # Floor height below bottom of pipe with subtle LiDAR noise (1.5mm)
    fz = np.full(n_floor, float(min_b[2] - floor_z_offset)) + rng.normal(0, 0.002, n_floor)
    floor_pts = np.column_stack((fx, fy, fz))
    
    # 2. Main vertical background wall behind the pipe
    n_wall1 = int(min(10000, max(5000, len(pts) * 0.10)))
    wall1_x_offset = float(max(0.18, span[0] * 0.25))
    
    # Wall running parallel along Y-Z plane behind the pipe (X = min_b[0] - offset)
    wx1 = np.full(n_wall1, float(min_b[0] - wall1_x_offset)) + rng.normal(0, 0.0025, n_wall1)
    wy1 = rng.uniform(float(min_b[1] - floor_margin_y * 0.8), float(max_b[1] + floor_margin_y * 0.8), n_wall1)
    wz1 = rng.uniform(float(min_b[2] - floor_z_offset), float(max_b[2] + floor_z_offset * 1.5), n_wall1)
    wall1_pts = np.column_stack((wx1, wy1, wz1))
    
    # 3. Secondary perpendicular wall forming a corner room
    n_wall2 = int(n_wall1 * 0.6)
    wx2 = rng.uniform(float(min_b[0] - wall1_x_offset), float(max_b[0] + floor_margin_x * 0.5), n_wall2)
    wy2 = np.full(n_wall2, float(max_b[1] + floor_margin_y * 0.5)) + rng.normal(0, 0.0025, n_wall2)
    wz2 = rng.uniform(float(min_b[2] - floor_z_offset), float(max_b[2] + floor_z_offset * 1.5), n_wall2)
    wall2_pts = np.column_stack((wx2, wy2, wz2))
    
    scene_pts = np.vstack((pts, floor_pts, wall1_pts, wall2_pts))
    scene_path = os.path.join(OUT_DIR, spec['scene_name'])
    save_laz(scene_path, scene_pts)
    print(f"    -> Pipe: {len(pts):,}, Clutter: {len(floor_pts)+len(wall1_pts)+len(wall2_pts):,}, Total: {len(scene_pts):,}")

# Multi-pipe gallery scene: Pipe 1 and Pipe 4 in the same plant room
p1_path = os.path.join(pcd_dir, 'pipe1.pcd')
p4_path = os.path.join(pcd_dir, 'pipe4.pcd')
if os.path.exists(p1_path) and os.path.exists(p4_path):
    pts1 = np.asarray(read_pcd(p1_path).points, dtype=np.float64)
    pts4 = np.asarray(read_pcd(p4_path).points, dtype=np.float64)
    # Shift pipe 4 relative to pipe 1 so they sit parallel in the room
    pts4_shifted = pts4 - pts4.mean(axis=0) + pts1.mean(axis=0) + np.array([0.9, 0.2, 0.15])
    
    combined_pipes = np.vstack((pts1, pts4_shifted))
    c_min = combined_pipes.min(axis=0)
    c_max = combined_pipes.max(axis=0)
    
    n_f = 14000
    fx = rng.uniform(float(c_min[0] - 0.5), float(c_max[0] + 0.5), n_f)
    fy = rng.uniform(float(c_min[1] - 0.5), float(c_max[1] + 0.5), n_f)
    fz = np.full(n_f, float(c_min[2] - 0.25)) + rng.normal(0, 0.002, n_f)
    floor_pts = np.column_stack((fx, fy, fz))
    
    n_w = 10000
    wx = np.full(n_w, float(c_min[0] - 0.3)) + rng.normal(0, 0.0025, n_w)
    wy = rng.uniform(float(c_min[1] - 0.5), float(c_max[1] + 0.5), n_w)
    wz = rng.uniform(float(c_min[2] - 0.25), float(c_max[2] + 0.5), n_w)
    wall_pts = np.column_stack((wx, wy, wz))
    
    multi_scene = np.vstack((combined_pipes, floor_pts, wall_pts))
    multi_path = os.path.join(OUT_DIR, 'real_plant_scene_multi_pipe_gallery.laz')
    save_laz(multi_path, multi_scene)
    print(f"  [SAVED] Multi-pipe gallery scene: {len(multi_scene):,} points")

# Copy everything to Debug and Release bin directories
print("\n=== Syncing Sample Datasets to Application Bin Folders ===")
bin_targets = [
    'bin/x64/Debug/net10.0-windows10.0.19041.0/Tools/SampleData',
    'bin/x64/Release/net10.0-windows10.0.19041.0/Tools/SampleData'
]

for target in bin_targets:
    if os.path.exists(os.path.dirname(target)):
        os.makedirs(target, exist_ok=True)
        for f in os.listdir(OUT_DIR):
            if f.endswith('.laz') or f.endswith('.pcd'):
                src_file = os.path.join(OUT_DIR, f)
                dst_file = os.path.join(target, f)
                shutil.copy2(src_file, dst_file)
        print(f"  Successfully synced {len(os.listdir(OUT_DIR))} files to {target}")

print("\nAll datasets built and synced successfully.")
