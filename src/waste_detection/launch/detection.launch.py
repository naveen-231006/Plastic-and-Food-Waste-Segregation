"""Launch file for waste detection with dual-camera fusion and weight sensor.

Launches:
- Detection node (YOLO or mock) for top camera → /top_camera/detected_objects
- Detection node (YOLO or mock) for side camera → /side_camera/detected_objects
- Load cell simulator → /load_cell/weight
- Sensor fusion node → /fused_detection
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

    enable_fusion_arg = DeclareLaunchArgument(
        'enable_fusion',
        default_value='true',
        description='Enable multi-camera + weight sensor fusion',
    )

    # ==================== TOP CAMERA DETECTION ====================
    # Mock detection for top camera
    mock_top = Node(
        package='waste_detection',
        executable='mock_detection_node',
        name='top_camera_detection_node',
        output='screen',
        parameters=[{'detection_rate': 1.0}],
        remappings=[
            ('/camera/image_raw', '/camera/image_raw'),
            ('/detected_objects', '/top_camera/detected_objects'),
        ],
        condition=IfCondition(LaunchConfiguration('use_mock')),
    )

    # YOLO detection for top camera
    yolo_top = Node(
        package='waste_detection',
        executable='yolo_detection_node',
        name='top_camera_detection_node',
        output='screen',
        parameters=[{
            'model_path': LaunchConfiguration('model_path'),
            'confidence_threshold': LaunchConfiguration('confidence_threshold'),
            'image_size': 640,
        }],
        remappings=[
            ('/camera/image_raw', '/camera/image_raw'),
            ('/detected_objects', '/top_camera/detected_objects'),
        ],
        condition=UnlessCondition(LaunchConfiguration('use_mock')),
    )

    # ==================== SIDE CAMERA DETECTION ====================
    # Mock detection for side camera
    mock_side = Node(
        package='waste_detection',
        executable='mock_detection_node',
        name='side_camera_detection_node',
        output='screen',
        parameters=[{'detection_rate': 1.0}],
        remappings=[
            ('/camera/image_raw', '/side_camera/image_raw'),
            ('/detected_objects', '/side_camera/detected_objects'),
        ],
        condition=IfCondition(LaunchConfiguration('use_mock')),
    )

    # YOLO detection for side camera
    yolo_side = Node(
        package='waste_detection',
        executable='yolo_detection_node',
        name='side_camera_detection_node',
        output='screen',
        parameters=[{
            'model_path': LaunchConfiguration('model_path'),
            'confidence_threshold': LaunchConfiguration('confidence_threshold'),
            'image_size': 640,
        }],
        remappings=[
            ('/camera/image_raw', '/side_camera/image_raw'),
            ('/detected_objects', '/side_camera/detected_objects'),
        ],
        condition=UnlessCondition(LaunchConfiguration('use_mock')),
    )

    # ==================== LEGACY SINGLE-CAMERA OUTPUT ====================
    # Also publish to /detected_objects for backward compatibility
    mock_legacy = Node(
        package='waste_detection',
        executable='mock_detection_node',
        name='waste_detection_node',
        output='screen',
        parameters=[{'detection_rate': 1.0}],
        condition=IfCondition(LaunchConfiguration('use_mock')),
    )

    yolo_legacy = Node(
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

    # ==================== LOAD CELL SIMULATOR ====================
    load_cell_node = Node(
        package='waste_detection',
        executable='load_cell_sim_node',
        name='load_cell_sim_node',
        output='screen',
        parameters=[{
            'publish_rate': 5.0,
            'noise_stddev': 2.0,
            'simulate_anomalies': True,
            'anomaly_probability': 0.15,
        }],
        condition=IfCondition(LaunchConfiguration('enable_fusion')),
    )

    # ==================== SENSOR FUSION ====================
    fusion_node = Node(
        package='waste_detection',
        executable='sensor_fusion_node',
        name='sensor_fusion_node',
        output='screen',
        parameters=[{
            'fusion_weight_top': 0.6,
            'fusion_weight_side': 0.4,
            'weight_enabled': True,
            'confidence_threshold': 0.4,
        }],
        condition=IfCondition(LaunchConfiguration('enable_fusion')),
    )

    return LaunchDescription([
        use_mock_arg,
        model_path_arg,
        confidence_arg,
        enable_fusion_arg,
        # Top camera detection
        mock_top,
        yolo_top,
        # Side camera detection
        mock_side,
        yolo_side,
        # Legacy single-camera output
        mock_legacy,
        yolo_legacy,
        # Novelty: weight sensor + fusion
        load_cell_node,
        fusion_node,
    ])
