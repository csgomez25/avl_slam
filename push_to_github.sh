#!/bin/bash
# ═══════════════════════════════════════════════════════════════
# Push AVL SLAM repo to GitHub
# ═══════════════════════════════════════════════════════════════
#
# Prerequisites:
#   1. GitHub CLI installed: sudo apt install gh
#      OR git configured with SSH key / personal access token
#   2. Run this from the avl_slam directory
#
# Usage:
#   cd ~/avl_slam_ws/src/avl_slam
#   chmod +x push_to_github.sh
#   ./push_to_github.sh
#
# ═══════════════════════════════════════════════════════════════

set -e

REPO_NAME="avl_slam"
GITHUB_USER="cbmusonda"

echo "═══ Initializing git repo ═══"
git init
git add .
git commit -m "Initial commit: multi-camera BEV + nav2 costmap for autonomous navigation

- avl_cam_bev: depth-based BEV from 4 cameras (3x ZED X + RealSense D455)
  - 4 numbered launch files for incremental testing
  - Config-driven camera parameters (YAML + launch arg overrides)
  - IPM projection, no learned depth needed

- avl_costmap: nav2 costmap_2d sensor fusion
  - Velodyne VLP-16 + ZED X depth + RealSense D455
  - Local (rolling) + global (RTAB-Map static) costmaps
  - Ready for A* path planning

Platform: Jetson AGX Orin, ROS2 Humble, JetPack 6.x"

echo ""
echo "═══ Creating GitHub repo ═══"

# Option A: Using GitHub CLI (recommended)
if command -v gh &> /dev/null; then
    echo "  Using GitHub CLI..."
    gh repo create $GITHUB_USER/$REPO_NAME \
        --public \
        --description "Multi-camera BEV perception & nav2 costmap for autonomous vehicle navigation (ROS2 Humble, Jetson AGX Orin)" \
        --source . \
        --remote origin \
        --push
    echo ""
    echo "  ✓ Repo created and pushed!"
    echo "  https://github.com/$GITHUB_USER/$REPO_NAME"
    exit 0
fi

# Option B: Manual (if gh CLI not installed)
echo "  GitHub CLI not found. Setting up remote manually..."
echo ""
echo "  First, create the repo on GitHub:"
echo "    1. Go to https://github.com/new"
echo "    2. Name: $REPO_NAME"
echo "    3. Description: Multi-camera BEV perception & nav2 costmap for autonomous vehicle navigation"
echo "    4. Public, no README (we already have one)"
echo "    5. Click Create"
echo ""
echo "  Then run:"
echo "    git remote add origin git@github.com:$GITHUB_USER/$REPO_NAME.git"
echo "    git branch -M main"
echo "    git push -u origin main"
echo ""
echo "  Or with HTTPS:"
echo "    git remote add origin https://github.com/$GITHUB_USER/$REPO_NAME.git"
echo "    git branch -M main"
echo "    git push -u origin main"
