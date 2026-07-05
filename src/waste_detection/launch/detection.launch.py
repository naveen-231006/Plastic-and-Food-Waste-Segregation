"""Launch file for waste detection with dual-camera fusion and weight sensor.

Launches:
- Detection node (YOLO / TensorRT / mock) for top camera → /top_camera/detected_objects
- Detection node (YOLO / TensorRT / mock) for side camera → /side_camera/detected_objects
- Load cell simulator → /load_cell/weight
- Sensor fusion node → /fused_detection

Detection modes:
- use_mock:=true             → Mock detection (no model needed)
- use_mock:=false             → YOLO PyTorch inference (best.pt)
- use_mock:=false use_trt:=true → TensorRT optimized inference (best.engine)
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch.conditions import IfCondition, UnlessCondition
from launch_ros.actions import Node


def _resolve_detection_nodes(context, *args, **kwargs):
    """Resolve which detection nodes to launch based on use_mock and use_trt."""
    use_mock = context.launch_configurations.get('use_mock', 'true').lower()
    use_trt = context.launch_configurations.get('use_trt', 'false').lower()
    model_path = context.launch_configurations.get('model_path', '')
    engine_path = context.launch_configurations.get('engine_path', '')
    conf_threshold = context.launch_configurations.get('confidence_threshold', '0.5')

    nodes = []

    if use_mock == 'true':
        # ── MOCK DETECTION ──────────────────────────────────────
        nodes.append(Node(
            package='waste_detection',
            executable='mock_detection_node',
            name='top_camera_detection_node',
            output='screen',
            parameters=[{
                'detection_rate': 1.0,
                'image_topic': '/camera/image_raw',
            }],
            remappings=[
                ('/detected_objects', '/top_camera/detected_objects'),
            ],
        ))
        nodes.append(Node(
            package='waste_detection',
            executable='mock_detection_node',
            name='side_camera_detection_node',
            output='screen',
            parameters=[{
                'detection_rate': 1.0,
                'image_topic': '/side_camera/image_raw',
            }],
            remappings=[
                ('/detected_objects', '/side_camera/detected_objects'),
            ],
        ))
        nodes.append(Node(
            package='waste_detection',
            executable='mock_detection_node',
            name='waste_detection_node',
            output='screen',
            parameters=[{
                'detection_rate': 1.0,
                'image_topic': '/camera/image_raw',
            }],
        ))

    elif use_trt == 'true':
        # ── TENSORRT DETECTION ──────────────────────────────────
        trt_params = {
            'engine_path': engine_path,
            'confidence_threshold': float(conf_threshold),
            'image_size': 640,
        }
        nodes.append(Node(
            package='waste_detection',
            executable='trt_detection_node',
            name='top_camera_detection_node',
            output='screen',
            parameters=[trt_params],
            remappings=[
                ('/camera/image_raw', '/camera/image_raw'),
                ('/detected_objects', '/top_camera/detected_objects'),
            ],
        ))
        nodes.append(Node(
            package='waste_detection',
            executable='trt_detection_node',
            name='side_camera_detection_node',
            output='screen',
            parameters=[trt_params],
            remappings=[
                ('/camera/image_raw', '/side_camera/image_raw'),
                ('/detected_objects', '/side_camera/detected_objects'),
            ],
        ))
        nodes.append(Node(
            package='waste_detection',
            executable='trt_detection_node',
            name='waste_detection_node',
            output='screen',
            parameters=[trt_params],
        ))

    else:
        # ── YOLO PYTORCH DETECTION ──────────────────────────────
        yolo_params = {
            'model_path': model_path,
            'confidence_threshold': float(conf_threshold),
            'image_size': 640,
        }
        nodes.append(Node(
            package='waste_detection',
            executable='yolo_detection_node',
            name='top_camera_detection_node',
            output='screen',
            parameters=[yolo_params],
            remappings=[
                ('/camera/image_raw', '/camera/image_raw'),
                ('/detected_objects', '/top_camera/detected_objects'),
            ],
        ))
        nodes.append(Node(
            package='waste_detection',
            executable='yolo_detection_node',
            name='side_camera_detection_node',
            output='screen',
            parameters=[yolo_params],
            remappings=[
                ('/camera/image_raw', '/side_camera/image_raw'),
                ('/detected_objects', '/side_camera/detected_objects'),
            ],
        ))
        nodes.append(Node(
            package='waste_detection',
            executable='yolo_detection_node',
            name='waste_detection_node',
            output='screen',
            parameters=[yolo_params],
        ))

    return nodes


def generate_launch_description():
    use_mock_arg = DeclareLaunchArgument(
        'use_mock',
        default_value='true',
        description='Use mock detection (true) or real model (false)',
    )

    use_trt_arg = DeclareLaunchArgument(
        'use_trt',
        default_value='false',
        description='Use TensorRT engine (true) or PyTorch model (false). '
                    'Only used when use_mock is false.',
    )

    model_path_arg = DeclareLaunchArgument(
        'model_path',
        default_value='',
        description='Path to YOLO best.pt model file',
    )

    engine_path_arg = DeclareLaunchArgument(
        'engine_path',
        default_value='',
        description='Path to TensorRT best.engine file',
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

    # ==================== DETECTION NODES (resolved at launch time) ===========
    detection_nodes = OpaqueFunction(function=_resolve_detection_nodes)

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
        use_trt_arg,
        model_path_arg,
        engine_path_arg,
        confidence_arg,
        enable_fusion_arg,
        # Detection nodes (mock / YOLO / TensorRT)
        detection_nodes,
        # Novelty: weight sensor + fusion
        load_cell_node,
        fusion_node,
    ])
