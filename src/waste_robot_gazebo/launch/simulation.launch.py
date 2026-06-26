"""Launch file for the waste sorting Gazebo simulation.

Starts:
1. Gazebo Jetty with the waste_sorting.sdf world
2. Spawns the robot from URDF
3. Starts ros_gz_bridge for camera topics
4. Starts ros2_control controller manager and controllers
"""

import os
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    ExecuteProcess,
    RegisterEventHandler,
    TimerAction,
)
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration, PathJoinSubstitution
from launch.conditions import IfCondition
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    # Package paths
    pkg_gazebo = get_package_share_directory('waste_robot_gazebo')
    pkg_description = get_package_share_directory('waste_robot_description')
    pkg_ros_gz_sim = get_package_share_directory('ros_gz_sim')

    # Launch arguments
    gui_arg = DeclareLaunchArgument(
        'gui', default_value='true',
        description='Start Gazebo with GUI'
    )

    # Paths
    world_file = os.path.join(pkg_gazebo, 'worlds', 'waste_sorting.sdf')
    bridge_config = os.path.join(pkg_gazebo, 'config', 'bridge.yaml')
    xacro_file = os.path.join(pkg_description, 'urdf', 'waste_robot.urdf.xacro')
    controllers_yaml = os.path.join(pkg_description, 'config', 'controllers.yaml')

    # Process URDF from xacro
    robot_description = Command(['xacro ', xacro_file])

    # Set model path for local Gazebo models
    models_path = os.path.join(pkg_gazebo, 'models')

    # ==================== NODES ====================

    # 1. Start Gazebo Jetty
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_ros_gz_sim, 'launch', 'gz_sim.launch.py')
        ),
        launch_arguments={
            'gz_args': f'-r {world_file}',
        }.items(),
    )

    # 2. Robot state publisher
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{'robot_description': robot_description}],
        output='screen',
    )

    # 3. Spawn robot in Gazebo
    spawn_robot = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=[
            '-topic', 'robot_description',
            '-name', 'waste_sorting_robot',
            '-x', '0', '-y', '0', '-z', '0',
        ],
        output='screen',
    )

    # 4. ros_gz_bridge for camera topics
    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        parameters=[{'config_file': bridge_config}],
        output='screen',
    )

    # 5. Spawn controllers (with delay to wait for Gazebo)
    joint_state_broadcaster_spawner = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['joint_state_broadcaster'],
        output='screen',
    )

    servo_controller_spawner = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['servo_position_controller'],
        output='screen',
    )

    # Delay controller spawning to ensure Gazebo is ready
    delayed_joint_state_broadcaster = TimerAction(
        period=5.0,
        actions=[joint_state_broadcaster_spawner],
    )

    delayed_servo_controller = TimerAction(
        period=7.0,
        actions=[servo_controller_spawner],
    )

    return LaunchDescription([
        gui_arg,

        # Set environment for local models
        ExecuteProcess(
            cmd=['bash', '-c', f'export GZ_SIM_RESOURCE_PATH=$GZ_SIM_RESOURCE_PATH:{models_path}'],
            output='screen',
        ),

        gazebo,
        robot_state_publisher,
        spawn_robot,
        bridge,
        delayed_joint_state_broadcaster,
        delayed_servo_controller,
    ])
