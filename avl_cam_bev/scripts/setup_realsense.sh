#!/bin/bash
# ═══════════════════════════════════════════════════════════════
# Build librealsense2 from source for Jetson AGX Orin
# The apt packages are x86-only and will NOT work on Jetson.
# Budget ~30-60 minutes for the full build.
# ═══════════════════════════════════════════════════════════════

set -e

echo "═══ Building librealsense2 from source for Jetson ═══"
echo "  This will take 30-60 minutes."
echo ""

# System dependencies
sudo apt-get update
sudo apt-get install -y \
    git cmake build-essential \
    libssl-dev libusb-1.0-0-dev \
    libgtk-3-dev libglfw3-dev \
    pkg-config libglu1-mesa-dev

# Clone librealsense
REALSENSE_DIR=~/librealsense
if [ -d "$REALSENSE_DIR" ]; then
    echo "  librealsense dir exists, pulling latest..."
    cd $REALSENSE_DIR && git pull
else
    git clone https://github.com/IntelRealSense/librealsense.git $REALSENSE_DIR
fi

cd $REALSENSE_DIR

# udev rules
sudo cp config/99-realsense-libusb.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules && sudo udevadm trigger

# Build with CUDA
mkdir -p build && cd build
cmake .. \
    -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_WITH_CUDA=true \
    -DBUILD_EXAMPLES=false \
    -DBUILD_GRAPHICAL_EXAMPLES=false \
    -DBUILD_PYTHON_BINDINGS=false
make -j$(nproc)
sudo make install

echo ""
echo "  ✓ librealsense2 installed"
echo ""

# Build RealSense ROS2 wrapper from source
echo "═══ Building realsense-ros from source ═══"

WORKSPACE=~/avl_slam_ws
cd $WORKSPACE/src

if [ -d "realsense-ros" ]; then
    echo "  realsense-ros dir exists, pulling latest..."
    cd realsense-ros && git checkout ros2-development && git pull
    cd ..
else
    git clone -b ros2-development https://github.com/IntelRealSense/realsense-ros.git
fi

cd $WORKSPACE
colcon build --symlink-install --packages-select realsense2_camera realsense2_description
source install/setup.bash

echo ""
echo "  ✓ RealSense ROS2 wrapper built"
echo "  Test with: rs-enumerate-devices"
echo "  Launch with: ros2 launch avl_cam_bev 3_bev_realsense_front.launch.py"
