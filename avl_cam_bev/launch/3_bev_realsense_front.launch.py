"""
Launch 3: BEV from RealSense D455 Front Camera only.
Tests the D455 independently after the librealsense source build.
Includes the RealSense camera driver launch.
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
        DeclareLaunchArgument('front_serial', default_value='',
            description='D455 serial (blank = first found)'),
        DeclareLaunchArgument('front_x', default_value='0.5'),
        DeclareLaunchArgument('front_y', default_value='0.0'),
        DeclareLaunchArgument('front_z', default_value='0.6'),
        DeclareLaunchArgument('front_pitch', default_value='0.15',
            description='Downward tilt in radians (~8.6 degrees)'),
    ]

    # RealSense camera driver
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

    tf_front = Node(
        package='tf2_ros', executable='static_transform_publisher',
        arguments=[
            '--x', LaunchConfiguration('front_x'),
            '--y', LaunchConfiguration('front_y'),
            '--z', LaunchConfiguration('front_z'),
            '--roll', '0',
            '--pitch', LaunchConfiguration('front_pitch'),
            '--yaw', '0',
            '--frame-id', 'base_link',
            '--child-frame-id', 'camera_link',
        ],
    )

    bev = Node(
        package='avl_cam_bev', executable='bev_node',
        name='bev_node', output='screen',
        parameters=[config, {
            'camera_names': ['front'],
            'cameras.front.enabled': True,
        }],
    )

    return LaunchDescription(args + [
        LogInfo(msg='═══ BEV Test: RealSense D455 Front Only ═══'),
        LogInfo(msg='  If this crashes, check librealsense2 source build'),
        realsense, tf_front, bev,
    ])
