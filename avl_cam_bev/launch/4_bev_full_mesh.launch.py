"""
Launch 4: Full 4-camera BEV mesh.
ZED X Left + Right + Rear + RealSense D455 Front.

This is the production config. Run AFTER testing each camera
individually with launch files 1, 2, and 3.
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, LogInfo, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from ament_index_python.packages import get_package_share_directory
import os


def generate_launch_description():
    pkg = get_package_share_directory('avl_cam_bev')
    config = os.path.join(pkg, 'config', 'cameras.yaml')

    args = [
        DeclareLaunchArgument('rear_serial', default_value='CHANGE_ME'),
        DeclareLaunchArgument('front_serial', default_value=''),
    ]

    # ── Static TFs ──────────────────────────────────────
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
            '--x', '-1.0', '--y', '0.0', '--z', '0.6',
            '--roll', '0', '--pitch', '0', '--yaw', '3.14159',
            '--frame-id', 'base_link',
            '--child-frame-id', 'zed_rear_camera_frame',
        ],
    )

    tf_front = Node(
        package='tf2_ros', executable='static_transform_publisher',
        arguments=[
            '--x', '0.5', '--y', '0.0', '--z', '0.6',
            '--roll', '0', '--pitch', '0.15', '--yaw', '0',
            '--frame-id', 'base_link',
            '--child-frame-id', 'camera_link',
        ],
    )

    # ── RealSense D455 Driver ───────────────────────────
    realsense = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([
                FindPackageShare('realsense2_camera'), 'launch', 'rs_launch.py'
            ])
        ),
        launch_arguments={
            'camera_namespace': 'front',
            'camera_name': 'front',
            'serial_no': LaunchConfiguration('front_serial'),
            'enable_depth': 'true',
            'enable_color': 'true',
            'align_depth.enable': 'true',
            'pointcloud.enable': 'true',
            'depth_module.profile': '640x480x30',
            'rgb_camera.profile': '640x480x30',
        }.items(),
    )

    # ── BEV Node ────────────────────────────────────────
    bev = Node(
        package='avl_cam_bev', executable='bev_node',
        name='bev_node', output='screen',
        parameters=[config, {
            'camera_names': ['left', 'right', 'rear', 'front'],
            'cameras.left.enabled': True,
            'cameras.right.enabled': True,
            'cameras.rear.enabled': True,
            'cameras.front.enabled': True,
        }],
    )

    return LaunchDescription(args + [
        LogInfo(msg='═══ BEV: Full 4-Camera Mesh ═══'),
        LogInfo(msg='  All cameras → unified BEV'),
        tf_left, tf_right, tf_rear, tf_front,
        realsense, bev,
    ])
