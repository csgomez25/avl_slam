# AVL SLAM — Full Setup Guide

Step-by-step instructions for setting up the AVL SLAM workspace on a Jetson AGX Orin.

---

## 1. System Prerequisites

Ensure your Jetson is running JetPack 6.x with ROS2 Humble installed:

```bash
# Verify ROS2
ros2 --version

# Install nav2 packages
sudo apt install ros-humble-nav2-costmap-2d \
                 ros-humble-nav2-lifecycle-manager \
                 ros-humble-rqt-image-view \
                 ros-humble-tf2-ros
```

## 2. Create the Workspace

```bash
mkdir -p ~/avl_slam_ws/src
cd ~/avl_slam_ws/src
git clone https://github.com/cbmusonda/avl_slam.git
```

## 3. ZED SDK & Wrapper

Install ZED SDK 4.x from the Stereolabs website for Jetson, then update the ROS2 wrapper:

```bash
chmod +x avl_slam/avl_cam_bev/scripts/update_zed_wrapper.sh
./avl_slam/avl_cam_bev/scripts/update_zed_wrapper.sh
```

Verify your cameras are detected:

```bash
/usr/local/zed/tools/ZED_Explorer -a
```

You should see serial numbers for all connected ZED X cameras. Note the rear camera serial once the mount is installed.

## 4. RealSense D455 (Optional — Jetson Source Build)

The apt packages for RealSense are x86-only. On Jetson, you must build from source:

```bash
chmod +x avl_slam/avl_cam_bev/scripts/setup_realsense.sh
./avl_slam/avl_cam_bev/scripts/setup_realsense.sh
```

This takes 30–60 minutes. It builds `librealsense2` with CUDA support and the ROS2 wrapper.

## 5. Python Dependencies

```bash
pip install transforms3d --break-system-packages
```

## 6. Build

```bash
cd ~/avl_slam_ws

# Deactivate conda if active
conda deactivate 2>/dev/null

colcon build --symlink-install \
  --packages-select avl_cam_bev avl_costmap \
  --cmake-args -DCMAKE_BUILD_TYPE=Release

source install/setup.bash
```

## 7. Verify

```bash
# Check packages are installed
ros2 pkg list | grep avl

# Should see:
# avl_cam_bev
# avl_costmap
```

## 8. Test BEV

Follow the numbered launch files in order. See the main README for the full testing workflow.

---

## Troubleshooting

**ZED cameras not detected:** Check USB connections, ensure ZED SDK is installed, run `ZED_Explorer -a`.

**RealSense crashes on launch:** Verify librealsense2 was built from source (not apt). Run `rs-enumerate-devices` to check.

**Transform errors:** The BEV launch files publish their own static TFs. If you see TF warnings, check that `base_link` exists (either from SLAM or from a manual static publisher).

**Build fails with missing dependencies:** Run `rosdep install --from-paths src --ignore-src -r -y` from the workspace root.
