"""Launch file for the waste sorting controller node."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    reset_delay_arg = DeclareLaunchArgument(
        'reset_delay',
        default_value='2.0',
        description='Seconds to hold servo position before resetting to neutral',
    )

    sorting_node = Node(
        package='waste_sorting_controller',
        executable='sorting_node',
        name='sorting_node',
        output='screen',
        parameters=[{
            'reset_delay': LaunchConfiguration('reset_delay'),
            'servo_topic': '/servo_position_controller/commands',
        }],
    )

    return LaunchDescription([
        reset_delay_arg,
        sorting_node,
    ])
