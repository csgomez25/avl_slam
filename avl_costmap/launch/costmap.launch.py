"""
AVL Costmap — Standalone launch for local + global costmap.
Fuses Velodyne VLP-16 + ZED X depth cameras via nav2 costmap_2d.
Run alongside avl_slam's slam.launch.py.
"""

import os
import lifecycle_msgs.msg

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, EmitEvent, LogInfo
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import LifecycleNode
from launch_ros.events.lifecycle import ChangeState
from launch_ros.event_handlers import OnStateTransition
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    pkg = get_package_share_directory('avl_costmap')
    default_config = os.path.join(pkg, 'config', 'costmap.yaml')

    args = [
        DeclareLaunchArgument('costmap_config', default_value=default_config),
        DeclareLaunchArgument('use_sim_time', default_value='false'),
    ]

    # Local Costmap (lifecycle node)
    local_costmap = LifecycleNode(
        package='nav2_costmap_2d',
        executable='nav2_costmap_2d',
        name='local_costmap',
        namespace='',
        output='screen',
        parameters=[
            LaunchConfiguration('costmap_config'),
            {'use_sim_time': LaunchConfiguration('use_sim_time')},
        ],
    )

    configure_local = EmitEvent(
        event=ChangeState(
            lifecycle_node_matcher=lambda node: node == local_costmap,
            transition_id=lifecycle_msgs.msg.Transition.TRANSITION_CONFIGURE,
        ),
    )

    activate_local = EmitEvent(
        event=ChangeState(
            lifecycle_node_matcher=lambda node: node == local_costmap,
            transition_id=lifecycle_msgs.msg.Transition.TRANSITION_ACTIVATE,
        ),
    )

    # Global Costmap (lifecycle node)
    global_costmap = LifecycleNode(
        package='nav2_costmap_2d',
        executable='nav2_costmap_2d',
        name='global_costmap',
        namespace='',
        output='screen',
        parameters=[
            LaunchConfiguration('costmap_config'),
            {'use_sim_time': LaunchConfiguration('use_sim_time')},
        ],
    )

    configure_global = EmitEvent(
        event=ChangeState(
            lifecycle_node_matcher=lambda node: node == global_costmap,
            transition_id=lifecycle_msgs.msg.Transition.TRANSITION_CONFIGURE,
        ),
    )

    activate_global = EmitEvent(
        event=ChangeState(
            lifecycle_node_matcher=lambda node: node == global_costmap,
            transition_id=lifecycle_msgs.msg.Transition.TRANSITION_ACTIVATE,
        ),
    )

    return LaunchDescription(args + [
        LogInfo(msg='═══ AVL Costmap Starting ═══'),
        LogInfo(msg='  Fusing: Velodyne + ZED X left/right/rear'),
        LogInfo(msg='  Output: /local_costmap/costmap → feed to A*'),
        LogInfo(msg='  Voxels: /local_costmap/voxel_grid → view in RViz'),

        local_costmap,
        configure_local,
        activate_local,

        global_costmap,
        configure_global,
        activate_global,
    ])
