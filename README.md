# AVL SLAM — Autonomous Vehicle Perception & Navigation

Multi-camera Bird's-Eye-View (BEV) mapping with sensor-fused costmap generation for autonomous navigation on ROS2.

---

## Overview

AVL SLAM is a modular perception and navigation stack for an autonomous ground vehicle built on **ROS2 Humble** and deployed to a **Jetson AGX Orin**. The system fuses data from multiple depth cameras and a LiDAR into a unified bird's-eye-view representation and obstacle costmap suitable for A* path planning.

### Key Capabilities

- **Multi-Camera BEV Projection** — Depth-based inverse perspective mapping (IPM) from up to 4 cameras, stitched into a single bird's-eye-view occupancy grid
- **Sensor-Fused Costmap** — Nav2 `costmap_2d` configuration fusing Velodyne VLP-16 LiDAR with ZED X and RealSense depth data for local and global obstacle mapping
- **Incremental Testing** — Numbered launch files let you validate each camera independently before running the full pipeline
- **Config-Driven Design** — All camera parameters (serial numbers, mount positions, frame IDs) are externalized to YAML and overridable at launch time without rebuilding

---

## System Architecture

```
                    ┌─────────────────────────────────┐
                    │         Sensor Suite             │
                    │                                  │
                    │  ZED X Left ──┐                  │
                    │  ZED X Right ─┤  Depth + RGB     │
                    │  ZED X Rear ──┤  PointCloud2     │
                    │  D455 Front ──┘                  │
                    │  Velodyne VLP-16  ── PointCloud2 │
                    └────────────┬────────────────────┘
                                 │
                    ┌────────────▼────────────────────┐
                    │        avl_cam_bev              │
                    │                                  │
                    │  Depth → IPM → BEV per camera   │
                    │  Stitch → /bev/occupancy_grid   │
                    │          /bev/image_raw          │
                    └────────────┬────────────────────┘
                                 │
                    ┌────────────▼────────────────────┐
                    │        avl_costmap              │
                    │                                  │
                    │  nav2 costmap_2d                 │
                    │  Voxel layers per sensor         │
                    │  Inflation + static map          │
                    │  → /local_costmap/costmap        │
                    │  → /global_costmap/costmap       │
                    └────────────┬────────────────────┘
                                 │
                    ┌────────────▼────────────────────┐
                    │     Path Planner (A*)            │
                    │  NavFn / custom planner          │
                    │  Reads OccupancyGrid             │
                    └─────────────────────────────────┘
```

---

## Hardware

| Component | Model | Notes |
|-----------|-------|-------|
| Compute | Jetson AGX Orin | JetPack 6.x, ROS2 Humble |
| Stereo Camera (Left) | ZED X | SN `43779087` |
| Stereo Camera (Right) | ZED X | SN `47753728` |
| Stereo Camera (Rear) | ZED X | SN TBD (mount in progress) |
| Depth Camera (Front) | Intel RealSense D455 | Requires source build on Jetson |
| LiDAR | Velodyne VLP-16 | 360° point cloud, integrated with RTAB-Map |

---

## Repository Structure

```
avl_slam/
├── avl_cam_bev/                       # BEV perception package
│   ├── config/
│   │   └── cameras.yaml               # All camera parameters (edit here)
│   ├── launch/
│   │   ├── 1_bev_zed_left_right.launch.py   # Test: 2 known ZEDs
│   │   ├── 2_bev_add_rear_zed.launch.py     # Test: add rear ZED
│   │   ├── 3_bev_realsense_front.launch.py  # Test: D455 alone
│   │   └── 4_bev_full_mesh.launch.py        # Production: all 4 cameras
│   ├── avl_cam_bev/
│   │   ├── ipm.py                     # IPM math (homography, warp)
│   │   └── bev_node.py                # ROS2 BEV node
│   ├── scripts/
│   │   ├── setup_realsense.sh         # Build librealsense2 for Jetson
│   │   └── update_zed_wrapper.sh      # Update ZED ROS2 wrapper
│   ├── package.xml
│   └── setup.py
│
├── avl_costmap/                       # Nav2 costmap package
│   ├── config/
│   │   └── costmap.yaml               # Local + global costmap config
│   ├── launch/
│   │   └── costmap.launch.py          # Standalone costmap launch
│   ├── CMakeLists.txt
│   └── package.xml
│
├── docs/
│   ├── SETUP.md                       # Full setup guide
│   └── CAMERAS.md                     # Camera configuration reference
│
├── .gitignore
├── LICENSE
└── README.md                          # ← You are here
```

---

## Quick Start

### Prerequisites

- Jetson AGX Orin with JetPack 6.x
- ROS2 Humble (`ros-humble-desktop`)
- ZED SDK 4.x + ZED ROS2 Wrapper
- Nav2 packages: `sudo apt install ros-humble-nav2-costmap-2d ros-humble-nav2-lifecycle-manager`
- Python: `pip install transforms3d --break-system-packages`

### 1. Clone and Build

```bash
cd ~/avl_slam_ws/src
git clone https://github.com/cbmusonda/avl_slam.git

# Update ZED wrapper (recommended)
chmod +x avl_slam/avl_cam_bev/scripts/update_zed_wrapper.sh
./avl_slam/avl_cam_bev/scripts/update_zed_wrapper.sh

# Build
cd ~/avl_slam_ws
colcon build --symlink-install \
  --packages-select avl_cam_bev avl_costmap \
  --cmake-args -DCMAKE_BUILD_TYPE=Release
source install/setup.bash
```

### 2. Test BEV (Camera-by-Camera)

Each launch file is self-contained — publishes its own TFs and does not require SLAM to be running.

```bash
# Step 1: Start ZED cameras (separate terminal)
ros2 launch zed_wrapper zed_camera.launch.py \
  camera_model:=zedx serial_number:=43779087 camera_name:=zed_left

ros2 launch zed_wrapper zed_camera.launch.py \
  camera_model:=zedx serial_number:=47753728 camera_name:=zed_right

# Step 2: Launch BEV with the two known ZEDs
ros2 launch avl_cam_bev 1_bev_zed_left_right.launch.py

# Step 3: Visualize
ros2 run rqt_image_view rqt_image_view /bev/image_raw
```

Progress through the launch files in order as you bring each camera online:

| Launch | What It Does | When to Use |
|--------|-------------|-------------|
| `1_bev_zed_left_right` | BEV from 2 known ZEDs | First test |
| `2_bev_add_rear_zed` | Adds rear ZED (editable serial/mount) | After rear mount is installed |
| `3_bev_realsense_front` | D455 front camera BEV only | After librealsense source build |
| `4_bev_full_mesh` | All 4 cameras fused | Production |

### 3. Run the Costmap

```bash
# Terminal 1: SLAM pipeline
ros2 launch avl_slam slam.launch.py

# Terminal 2: Costmap (fuses LiDAR + all camera depth)
ros2 launch avl_costmap costmap.launch.py
```

The costmap publishes standard `nav_msgs/OccupancyGrid` on `/local_costmap/costmap` — any nav2 or custom A* planner can consume it directly.

---

## Camera Configuration

All camera parameters live in `avl_cam_bev/config/cameras.yaml`:

```yaml
left:
  enabled: true
  type: "zedx"
  serial: "43779087"
  mount_x: 0.5       # meters forward of base_link
  mount_y: -0.3      # meters left (negative = left)
  mount_z: 0.6       # height from ground
  mount_yaw: -0.785  # radians (facing direction)
```

Override at launch time without editing YAML:

```bash
ros2 launch avl_cam_bev 2_bev_add_rear_zed.launch.py \
  rear_serial:=12345678 \
  rear_x:=-0.8 rear_z:=0.55
```

See [docs/CAMERAS.md](docs/CAMERAS.md) for the full parameter reference.

---

## RealSense D455 on Jetson

The `apt` package `ros-humble-realsense2-camera` is x86-only and will not work on Jetson. You must build `librealsense2` from source with CUDA support:

```bash
chmod +x avl_cam_bev/scripts/setup_realsense.sh
./avl_cam_bev/scripts/setup_realsense.sh
```

This builds librealsense2 with `-DBUILD_WITH_CUDA=true` and the ROS2 wrapper against it. Budget ~30–60 minutes for the build.

---

## Output Topics

| Topic | Type | Description |
|-------|------|-------------|
| `/bev/image_raw` | `sensor_msgs/Image` | Stitched RGB bird's-eye-view |
| `/bev/occupancy_grid` | `nav_msgs/OccupancyGrid` | BEV occupancy for planning |
| `/local_costmap/costmap` | `nav_msgs/OccupancyGrid` | Fused local costmap for A* |
| `/global_costmap/costmap` | `nav_msgs/OccupancyGrid` | Global costmap (RTAB-Map + live) |
| `/local_costmap/voxel_grid` | `nav2_msgs/VoxelGrid` | 3D voxel grid (view in RViz) |

---

## Design Decisions

**Why depth-based BEV instead of learned methods (Lift-Splat, BEVFormer, etc.)?**
All four cameras have depth sensors, so there's no need for a depth prediction network. Direct depth-to-BEV projection via IPM is simpler, faster, and more predictable on embedded hardware.

**Why nav2 `costmap_2d` instead of a custom BEV costmap?**
It's battle-tested, supports layered sensor fusion out of the box (voxel layers, obstacle layers, inflation), and integrates directly with nav2 planners. No custom code needed — just YAML configuration.

**Why incremental launch files?**
Debugging a 4-camera system all at once is painful. Testing camera-by-camera catches issues early and validates each sensor independently before combining.

---

## Roadmap

- [x] Multi-camera BEV projection (ZED X left + right)
- [x] Nav2 costmap configuration with LiDAR + camera fusion
- [x] Modular launch files for incremental testing
- [x] RealSense D455 setup script for Jetson
- [ ] Rear ZED X integration (pending mount installation)
- [ ] Full RealSense D455 integration (pending Jetson driver build)
- [ ] End-to-end path planning with A*
- [ ] GPS integration for global navigation
- [ ] LiDAR + camera BEV fusion with configurable weighting

---

## Dependencies

| Package | Version | Notes |
|---------|---------|-------|
| ROS2 | Humble | `ros-humble-desktop` |
| ZED SDK | 4.x | + ZED ROS2 Wrapper |
| librealsense2 | Latest | Built from source on Jetson |
| nav2_costmap_2d | Humble | `sudo apt install ros-humble-nav2-costmap-2d` |
| RTAB-Map | Humble | For SLAM backend |
| transforms3d | Latest | `pip install transforms3d` |

---

## License

MIT

---

## Author

Chris Musonda — [cbmusonda](https://github.com/cbmusonda)
