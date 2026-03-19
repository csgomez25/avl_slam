#!/bin/bash
# ═══════════════════════════════════════════════════════════════
# Update ZED ROS2 Wrapper to latest version
# ═══════════════════════════════════════════════════════════════

set -e

WORKSPACE=~/avl_slam_ws

echo "═══ Updating ZED ROS2 Wrapper ═══"

cd $WORKSPACE/src

if [ -d "zed-ros2-wrapper" ]; then
    echo "  Existing wrapper found, pulling latest..."
    cd zed-ros2-wrapper
    git checkout master && git pull
    git submodule update --init --recursive
    cd ..
else
    echo "  Cloning ZED ROS2 wrapper..."
    git clone --recursive https://github.com/stereolabs/zed-ros2-wrapper.git
fi

cd $WORKSPACE

echo "  Building..."
colcon build --symlink-install \
    --packages-select zed_components zed_wrapper zed_interfaces \
    --cmake-args -DCMAKE_BUILD_TYPE=Release

source install/setup.bash

echo ""
echo "  ✓ ZED ROS2 wrapper updated and built"
echo "  Verify cameras: /usr/local/zed/tools/ZED_Explorer -a"
