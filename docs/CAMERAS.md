# Camera Configuration Reference

All camera parameters are defined in `avl_cam_bev/config/cameras.yaml` and can be overridden at launch time.

---

## Parameter Reference

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `enabled` | bool | `true` | Enable/disable this camera in the BEV |
| `type` | string | — | `"zedx"` or `"realsense"` |
| `serial` | string | — | Camera serial number |
| `model` | string | — | ZED model name (`zedx`, `zed2i`, etc.) |
| `mount_x` | float | — | Meters forward (+) / behind (-) `base_link` |
| `mount_y` | float | — | Meters left (+) / right (-) of `base_link` |
| `mount_z` | float | — | Height above ground in meters |
| `mount_yaw` | float | — | Facing direction in radians (0 = forward) |
| `depth_topic` | string | — | ROS2 topic for depth image |
| `rgb_topic` | string | — | ROS2 topic for color image |
| `info_topic` | string | — | ROS2 topic for camera info |
| `frame_id` | string | — | TF frame name for this camera |

## Current Camera Layout

```
            Front (D455)
              ▲ yaw=0
              │
     Left ◄───┼───► Right
   yaw=-0.785 │   yaw=0.785
     (ZED X)  │    (ZED X)
              │
              ▼ yaw=π
           Rear (ZED X)
```

## Serial Numbers

| Camera | Serial | Status |
|--------|--------|--------|
| ZED X Left | `43779087` | Active |
| ZED X Right | `47753728` | Active |
| ZED X Rear | TBD | Mount in progress |
| RealSense D455 | — | Requires Jetson source build |

To find serial numbers:

```bash
# ZED cameras
/usr/local/zed/tools/ZED_Explorer -a

# RealSense cameras
rs-enumerate-devices | grep Serial
```

## Launch Argument Overrides

Every camera parameter can be overridden at launch without editing YAML:

```bash
ros2 launch avl_cam_bev 2_bev_add_rear_zed.launch.py \
  rear_serial:=12345678 \
  rear_x:=-1.0 \
  rear_y:=0.0 \
  rear_z:=0.6 \
  rear_yaw:=3.14159
```
