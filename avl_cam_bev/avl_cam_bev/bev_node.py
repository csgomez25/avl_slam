"""
BEV Node — ROS2 node that subscribes to depth images from multiple cameras,
projects each into a bird's-eye-view grid, and publishes the stitched result
as both an Image and an OccupancyGrid.
"""

import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from sensor_msgs.msg import Image, CameraInfo
from nav_msgs.msg import OccupancyGrid
from geometry_msgs.msg import Pose
from std_msgs.msg import Header

from . import ipm


class BevNode(Node):
    def __init__(self):
        super().__init__('bev_node')

        # Declare parameters
        self.declare_parameter('camera_names', ['left', 'right'])
        self.declare_parameter('base_frame', 'base_link')
        self.declare_parameter('publish_rate', 10.0)
        self.declare_parameter('blend_mode', 'overlay')
        self.declare_parameter('bev.width_m', 20.0)
        self.declare_parameter('bev.height_m', 20.0)
        self.declare_parameter('bev.resolution', 20.0)
        self.declare_parameter('bev.center_x_m', 5.0)
        self.declare_parameter('bev.center_y_m', 0.0)

        self.camera_names = self.get_parameter('camera_names').value
        self.base_frame = self.get_parameter('base_frame').value
        self.blend_mode = self.get_parameter('blend_mode').value

        self.bev_params = {
            'width_m': self.get_parameter('bev.width_m').value,
            'height_m': self.get_parameter('bev.height_m').value,
            'resolution': self.get_parameter('bev.resolution').value,
            'center_x_m': self.get_parameter('bev.center_x_m').value,
            'center_y_m': self.get_parameter('bev.center_y_m').value,
        }

        # QoS for sensor data
        sensor_qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=1,
        )

        # Per-camera state
        self.cameras = {}
        for name in self.camera_names:
            prefix = f'cameras.{name}'
            self.declare_parameter(f'{prefix}.enabled', True)
            self.declare_parameter(f'{prefix}.mount_x', 0.0)
            self.declare_parameter(f'{prefix}.mount_y', 0.0)
            self.declare_parameter(f'{prefix}.mount_z', 0.0)
            self.declare_parameter(f'{prefix}.mount_yaw', 0.0)
            self.declare_parameter(f'{prefix}.mount_pitch', 0.0)
            self.declare_parameter(f'{prefix}.depth_topic', '')
            self.declare_parameter(f'{prefix}.info_topic', '')

            enabled = self.get_parameter(f'{prefix}.enabled').value
            if not enabled:
                self.get_logger().info(f'Camera [{name}] disabled, skipping')
                continue

            cam = {
                'name': name,
                'mount': (
                    self.get_parameter(f'{prefix}.mount_x').value,
                    self.get_parameter(f'{prefix}.mount_y').value,
                    self.get_parameter(f'{prefix}.mount_z').value,
                ),
                'yaw': self.get_parameter(f'{prefix}.mount_yaw').value,
                'pitch': self.get_parameter(f'{prefix}.mount_pitch').value,
                'depth': None,
                'info': None,
            }

            depth_topic = self.get_parameter(f'{prefix}.depth_topic').value
            info_topic = self.get_parameter(f'{prefix}.info_topic').value

            self.create_subscription(
                Image, depth_topic,
                lambda msg, n=name: self._on_depth(n, msg),
                sensor_qos,
            )
            self.create_subscription(
                CameraInfo, info_topic,
                lambda msg, n=name: self._on_info(n, msg),
                sensor_qos,
            )

            self.cameras[name] = cam
            self.get_logger().info(
                f'Camera [{name}] subscribed: depth={depth_topic}'
            )

        # Publishers
        self.bev_image_pub = self.create_publisher(Image, '/bev/image_raw', 10)
        self.bev_grid_pub = self.create_publisher(
            OccupancyGrid, '/bev/occupancy_grid', 10
        )

        # Timer
        rate = self.get_parameter('publish_rate').value
        self.create_timer(1.0 / rate, self._timer_cb)

        self.get_logger().info(
            f'BEV node started with {len(self.cameras)} camera(s)'
        )

    def _on_depth(self, name, msg):
        if name in self.cameras:
            self.cameras[name]['depth'] = msg

    def _on_info(self, name, msg):
        if name in self.cameras:
            self.cameras[name]['info'] = {
                'fx': msg.k[0],
                'fy': msg.k[4],
                'cx': msg.k[2],
                'cy': msg.k[5],
            }

    def _decode_depth(self, msg):
        """Decode a depth Image message to a float32 numpy array in meters."""
        h, w = msg.height, msg.width
        if msg.encoding == '32FC1':
            return np.frombuffer(msg.data, dtype=np.float32).reshape(h, w)
        elif msg.encoding == '16UC1':
            raw = np.frombuffer(msg.data, dtype=np.uint16).reshape(h, w)
            return raw.astype(np.float32) / 1000.0
        else:
            self.get_logger().warn(f'Unknown depth encoding: {msg.encoding}')
            return np.zeros((h, w), dtype=np.float32)

    def _timer_cb(self):
        grids = []

        for name, cam in self.cameras.items():
            if cam['depth'] is None or cam['info'] is None:
                continue

            depth = self._decode_depth(cam['depth'])
            points = ipm.depth_to_pointcloud(depth, cam['info'])
            points = ipm.transform_points(
                points, cam['mount'], cam['yaw'], cam['pitch']
            )
            grid = ipm.points_to_bev(points, self.bev_params)
            grids.append(grid)

        if not grids:
            return

        bev = ipm.stitch_bev_grids(grids, self.blend_mode)
        stamp = self.get_clock().now().to_msg()

        # Publish as Image (mono8)
        img_msg = Image()
        img_msg.header = Header(stamp=stamp, frame_id=self.base_frame)
        img_msg.height, img_msg.width = bev.shape
        img_msg.encoding = 'mono8'
        img_msg.step = bev.shape[1]
        img_msg.data = bev.tobytes()
        self.bev_image_pub.publish(img_msg)

        # Publish as OccupancyGrid
        grid_msg = OccupancyGrid()
        grid_msg.header = Header(stamp=stamp, frame_id=self.base_frame)
        grid_msg.info.resolution = 1.0 / self.bev_params['resolution']
        grid_msg.info.width = bev.shape[1]
        grid_msg.info.height = bev.shape[0]

        origin = Pose()
        origin.position.x = -(
            self.bev_params['center_x_m']
            + self.bev_params['height_m'] / 2
        )
        origin.position.y = -(
            self.bev_params['center_y_m']
            + self.bev_params['width_m'] / 2
        )
        grid_msg.info.origin = origin

        # Convert 0-255 to 0-100 occupancy
        occ = (bev.astype(np.float32) / 255.0 * 100.0).astype(np.int8)
        grid_msg.data = occ.flatten().tolist()
        self.bev_grid_pub.publish(grid_msg)


def main(args=None):
    rclpy.init(args=args)
    node = BevNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
