"""
Full Waste Sorting Robot Simulation Launch

Brings up the complete pipeline:
1. Gazebo simulation with robot
2. Camera bridge
3. Waste detection (YOLO or mock)
4. Sorting controller
5. Waste object spawner
"""

import os

from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    TimerAction,
    SetEnvironmentVariable,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    # Package paths
    pkg_gazebo = get_package_share_directory('waste_robot_gazebo')
    pkg_detection = get_package_share_directory('waste_detection')
    pkg_sorting = get_package_share_directory('waste_sorting_controller')

    # ==================== LAUNCH ARGUMENTS ====================
    gui_arg = DeclareLaunchArgument(
        'gui', default_value='true',
        description='Start Gazebo with GUI',
    )

    use_mock_arg = DeclareLaunchArgument(
        'use_mock', default_value='true',
        description='Use mock detection (true) or real model (false)',
    )

    use_trt_arg = DeclareLaunchArgument(
        'use_trt', default_value='false',
        description='Use TensorRT engine instead of PyTorch (when use_mock is false)',
    )

    spawn_rate_arg = DeclareLaunchArgument(
        'spawn_rate', default_value='5.0',
        description='Seconds between waste object spawns',
    )

    # ==================== ENVIRONMENT ====================
    # Set model path so Gazebo can find our local models
    models_path = os.path.join(pkg_gazebo, 'models')
    set_gz_resource_path = SetEnvironmentVariable(
        'GZ_SIM_RESOURCE_PATH',
        models_path,
    )

    # ==================== 1. SIMULATION ====================
    simulation_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_gazebo, 'launch', 'simulation.launch.py')
        ),
        launch_arguments={
            'gui': LaunchConfiguration('gui'),
        }.items(),
    )

    # ==================== 2. DETECTION (delayed) ====================
    detection_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_detection, 'launch', 'detection.launch.py')
        ),
        launch_arguments={
            'use_mock': LaunchConfiguration('use_mock'),
            'use_trt': LaunchConfiguration('use_trt'),
        }.items(),
    )
    delayed_detection = TimerAction(
        period=10.0,  # Wait for Gazebo + camera to be ready
        actions=[detection_launch],
    )

    # ==================== 3. SORTING CONTROLLER (delayed) ====================
    sorting_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_sorting, 'launch', 'sorting.launch.py')
        ),
    )
    delayed_sorting = TimerAction(
        period=10.0,
        actions=[sorting_launch],
    )

    # ==================== 4. WASTE SPAWNER (delayed) ====================
    waste_spawner = Node(
        package='waste_robot_gazebo',
        executable='waste_spawner.py',
        name='waste_spawner_node',
        output='screen',
        parameters=[{
            'spawn_rate': LaunchConfiguration('spawn_rate'),
            'conveyor_speed': 0.3,
            'spawn_x': -0.8,
            'spawn_z': 0.7,
            'world_name': 'waste_sorting_world',
        }],
        prefix=['python3 '],
    )
    delayed_spawner = TimerAction(
        period=15.0,  # Wait for everything to stabilize
        actions=[waste_spawner],
    )

    return LaunchDescription([
        gui_arg,
        use_mock_arg,
        use_trt_arg,
        spawn_rate_arg,
        set_gz_resource_path,
        simulation_launch,
        delayed_detection,
        delayed_sorting,
        delayed_spawner,
    ])
