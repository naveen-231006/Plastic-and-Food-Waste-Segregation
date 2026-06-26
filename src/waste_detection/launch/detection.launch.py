"""Launch file for waste detection node.

Launches either the YOLO detection node or the mock detection node
depending on the use_mock argument.
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch.conditions import IfCondition, UnlessCondition
from launch_ros.actions import Node


def generate_launch_description():
    use_mock_arg = DeclareLaunchArgument(
        'use_mock',
        default_value='true',
        description='Use mock detection (true) or real YOLO (false)',
    )

    model_path_arg = DeclareLaunchArgument(
        'model_path',
        default_value='',
        description='Path to YOLO best.pt model file',
    )

    confidence_arg = DeclareLaunchArgument(
        'confidence_threshold',
        default_value='0.5',
        description='Minimum confidence threshold for detections',
    )

    # Mock detection node
    mock_node = Node(
        package='waste_detection',
        executable='mock_detection_node',
        name='waste_detection_node',
        output='screen',
        parameters=[{
            'detection_rate': 1.0,
        }],
        condition=IfCondition(LaunchConfiguration('use_mock')),
    )

    # YOLO detection node
    yolo_node = Node(
        package='waste_detection',
        executable='yolo_detection_node',
        name='waste_detection_node',
        output='screen',
        parameters=[{
            'model_path': LaunchConfiguration('model_path'),
            'confidence_threshold': LaunchConfiguration('confidence_threshold'),
            'image_size': 640,
        }],
        condition=UnlessCondition(LaunchConfiguration('use_mock')),
    )

    return LaunchDescription([
        use_mock_arg,
        model_path_arg,
        confidence_arg,
        mock_node,
        yolo_node,
    ])
