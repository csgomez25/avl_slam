"""
Launch 2: BEV with ZED X Left + Right + Rear.
Adds the rear ZED X with editable serial and mount parameters.
Override at launch: rear_serial:=12345678 rear_x:=-0.8 rear_z:=0.55
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, LogInfo
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
import os


def generate_launch_description():
    pkg = get_package_share_directory('avl_cam_bev')
    config = os.path.join(pkg, 'config', 'cameras.yaml')

    args = [
        DeclareLaunchArgument('rear_serial', default_value='CHANGE_ME',
            description='Rear ZED X serial (run ZED_Explorer -a)'),
        DeclareLaunchArgument('rear_x', default_value='-1.0'),
        DeclareLaunchArgument('rear_y', default_value='0.0'),
        DeclareLaunchArgument('rear_z', default_value='0.6'),
        DeclareLaunchArgument('rear_yaw', default_value='3.14159'),
    ]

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

    tf_rear = Node(
        package='tf2_ros', executable='static_transform_publisher',
        arguments=[
            '--x', LaunchConfiguration('rear_x'),
            '--y', LaunchConfiguration('rear_y'),
            '--z', LaunchConfiguration('rear_z'),
            '--roll', '0', '--pitch', '0',
            '--yaw', LaunchConfiguration('rear_yaw'),
            '--frame-id', 'base_link',
            '--child-frame-id', 'zed_rear_camera_frame',
        ],
    )

    bev = Node(
        package='avl_cam_bev', executable='bev_node',
        name='bev_node', output='screen',
        parameters=[config, {
            'camera_names': ['left', 'right', 'rear'],
            'cameras.left.enabled': True,
            'cameras.right.enabled': True,
            'cameras.rear.enabled': True,
        }],
    )

    return LaunchDescription(args + [
        LogInfo(msg='═══ BEV Test: ZED X Left + Right + Rear ═══'),
        LogInfo(msg='  Set rear_serial:=<your_serial> if not in YAML'),
        tf_left, tf_right, tf_rear, bev,
    ])
