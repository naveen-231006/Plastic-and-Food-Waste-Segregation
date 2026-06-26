"""Standalone RViz2 launch for monitoring the waste sorting robot."""

import os
from launch import LaunchDescription
from launch.substitutions import Command
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    pkg_description = get_package_share_directory('waste_robot_description')

    xacro_file = os.path.join(pkg_description, 'urdf', 'waste_robot.urdf.xacro')
    robot_description = Command(['xacro ', xacro_file])
    rviz_config = os.path.join(pkg_description, 'rviz', 'config.rviz')

    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{'robot_description': robot_description}],
        output='screen',
    )

    rviz2 = Node(
        package='rviz2',
        executable='rviz2',
        arguments=['-d', rviz_config],
        output='screen',
    )

    return LaunchDescription([
        robot_state_publisher,
        rviz2,
    ])
