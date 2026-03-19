"""
Launch 1: BEV from ZED X Left + Right only.
First test — confirm BEV works with the two known cameras.
Publishes its own static TFs; does NOT require SLAM to be running.
"""

from launch import LaunchDescription
from launch.actions import LogInfo
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
import os


def generate_launch_description():
    pkg = get_package_share_directory('avl_cam_bev')
    config = os.path.join(pkg, 'config', 'cameras.yaml')

    # Static TFs for left and right cameras
    tf_left = Node(
        package='tf2_ros', executable='static_transform_publisher',
        arguments=[
            '--x', '0.5', '--y', '-0.3', '--z', '0.6',
            '--roll', '0', '--pitch', '0', '--yaw', '-0.785',
            '--frame-id', 'base_link',
            '--child-frame-id', 'zed_left_camera_frame',
        ],
    )

    tf_right = Node(
        package='tf2_ros', executable='static_transform_publisher',
        arguments=[
            '--x', '0.5', '--y', '0.3', '--z', '0.6',
            '--roll', '0', '--pitch', '0', '--yaw', '0.785',
            '--frame-id', 'base_link',
            '--child-frame-id', 'zed_right_camera_frame',
        ],
    )

    bev = Node(
        package='avl_cam_bev', executable='bev_node',
        name='bev_node', output='screen',
        parameters=[config, {
            'camera_names': ['left', 'right'],
            'cameras.left.enabled': True,
            'cameras.right.enabled': True,
        }],
    )

    return LaunchDescription([
        LogInfo(msg='═══ BEV Test: ZED X Left + Right ═══'),
        LogInfo(msg='  Publishes own TFs — no SLAM needed'),
        tf_left, tf_right, bev,
    ])
