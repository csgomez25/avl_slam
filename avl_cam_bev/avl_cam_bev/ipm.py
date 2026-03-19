"""
Inverse Perspective Mapping (IPM) utilities for depth-based BEV projection.

Given a depth image and camera intrinsics, projects each pixel into 3D,
transforms to the vehicle frame, and rasterizes into a top-down BEV grid.
"""

import numpy as np

try:
    import transforms3d
except ImportError:
    transforms3d = None


def depth_to_pointcloud(depth_image, camera_info, max_depth=15.0):
    """
    Convert a depth image to a 3D point cloud in the camera frame.

    Args:
        depth_image: HxW float32 depth in meters
        camera_info: dict with 'fx', 'fy', 'cx', 'cy'
        max_depth: discard points beyond this range

    Returns:
        Nx3 numpy array of 3D points in camera frame
    """
    h, w = depth_image.shape[:2]
    fx, fy = camera_info['fx'], camera_info['fy']
    cx, cy = camera_info['cx'], camera_info['cy']

    u, v = np.meshgrid(np.arange(w), np.arange(h))
    z = depth_image.astype(np.float32)

    # Mask invalid depths
    valid = (z > 0.1) & (z < max_depth) & np.isfinite(z)

    z_valid = z[valid]
    u_valid = u[valid].astype(np.float32)
    v_valid = v[valid].astype(np.float32)

    x = (u_valid - cx) * z_valid / fx
    y = (v_valid - cy) * z_valid / fy

    return np.stack([x, y, z_valid], axis=-1)


def transform_points(points, translation, yaw, pitch=0.0, roll=0.0):
    """
    Transform 3D points from camera frame to vehicle (base_link) frame.

    Args:
        points: Nx3 array in camera frame
        translation: (tx, ty, tz) mount position relative to base_link
        yaw: mount yaw in radians
        pitch: mount pitch in radians (default 0)
        roll: mount roll in radians (default 0)

    Returns:
        Nx3 array in vehicle frame
    """
    if len(points) == 0:
        return points

    # Camera convention: Z forward, X right, Y down
    # Vehicle convention: X forward, Y left, Z up
    # Camera-to-vehicle rotation (no mount angles yet)
    cam_to_vehicle = np.array([
        [0, 0, 1],   # vehicle X = camera Z (forward)
        [-1, 0, 0],  # vehicle Y = -camera X (left)
        [0, -1, 0],  # vehicle Z = -camera Y (up)
    ], dtype=np.float32)

    # Mount rotation (yaw around Z, pitch around Y, roll around X)
    cy, sy = np.cos(yaw), np.sin(yaw)
    cp, sp = np.cos(pitch), np.sin(pitch)

    mount_rot = np.array([
        [cy * cp, -sy, cy * sp],
        [sy * cp, cy, sy * sp],
        [-sp, 0, cp],
    ], dtype=np.float32)

    # Combined: first cam_to_vehicle, then mount rotation
    R = mount_rot @ cam_to_vehicle
    t = np.array(translation, dtype=np.float32)

    return (points @ R.T) + t


def points_to_bev(points, bev_params):
    """
    Rasterize 3D points (in vehicle frame) into a top-down BEV grid.

    Args:
        points: Nx3 array in vehicle frame (X forward, Y left, Z up)
        bev_params: dict with 'width_m', 'height_m', 'resolution',
                    'center_x_m', 'center_y_m'

    Returns:
        2D numpy array (occupancy grid), values 0-255
    """
    w_m = bev_params['width_m']
    h_m = bev_params['height_m']
    res = bev_params['resolution']  # pixels per meter
    cx = bev_params.get('center_x_m', 0.0)
    cy = bev_params.get('center_y_m', 0.0)

    w_px = int(w_m * res)
    h_px = int(h_m * res)

    grid = np.zeros((h_px, w_px), dtype=np.uint8)

    if len(points) == 0:
        return grid

    # Filter to ground-level points (obstacles between 0.1m and 2.0m height)
    mask = (points[:, 2] > 0.1) & (points[:, 2] < 2.0)
    pts = points[mask]

    if len(pts) == 0:
        return grid

    # Vehicle frame to pixel coordinates
    # X (forward) maps to row (top of image = far ahead)
    # Y (left) maps to column
    px_x = ((cx + h_m / 2 - pts[:, 0]) * res).astype(np.int32)
    px_y = ((cy + w_m / 2 - pts[:, 1]) * res).astype(np.int32)

    # Clip to grid bounds
    valid = (px_x >= 0) & (px_x < h_px) & (px_y >= 0) & (px_y < w_px)
    px_x = px_x[valid]
    px_y = px_y[valid]

    grid[px_x, px_y] = 255

    return grid


def stitch_bev_grids(grids, mode='overlay'):
    """
    Combine multiple per-camera BEV grids into one.

    Args:
        grids: list of 2D numpy arrays (same shape)
        mode: 'overlay' (max) or 'average'

    Returns:
        Combined 2D numpy array
    """
    if not grids:
        return np.zeros((400, 400), dtype=np.uint8)

    if mode == 'overlay':
        return np.maximum.reduce(grids)
    elif mode == 'average':
        stack = np.stack(grids, axis=0).astype(np.float32)
        # Only average where at least one camera sees something
        count = (stack > 0).sum(axis=0).clip(min=1)
        return (stack.sum(axis=0) / count).astype(np.uint8)
    else:
        return np.maximum.reduce(grids)
