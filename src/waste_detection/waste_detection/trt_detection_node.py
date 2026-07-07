#!/usr/bin/env python3
"""
TensorRT Waste Detection Node

Uses a TensorRT-optimized YOLO engine for faster inference.
The engine file is exported from best.pt using:
    yolo export model=best.pt format=engine

This node is functionally identical to yolo_detection_node.py but
uses the .engine file for 2-5x faster inference on NVIDIA GPUs.

Note: Ultralytics handles TensorRT engines transparently via YOLO(),
so the API is the same as loading a .pt file.
"""

import os

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge

try:
    from waste_interfaces.msg import WasteDetection
except ImportError:
    WasteDetection = None

try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False


class TrtDetectionNode(Node):
    """ROS2 node that runs TensorRT-optimized YOLO inference on camera images."""

    # Map YOLO class names to waste categories (same as yolo_detection_node.py)
    LABEL_MAP = {
        # Plastic
        'bottle': 'plastic',
        'plastic_bottle': 'plastic',
        'cup': 'plastic',
        'plastic_cup': 'plastic',
        'plastic_bag': 'plastic',
        'plastic': 'plastic',
        'can': 'plastic',
        # Food
        'banana': 'food',
        'apple': 'food',
        'orange': 'food',
        'food': 'food',
        'food_waste': 'food',
        'food_box': 'food',
        'sandwich': 'food',
        'cake': 'food',
        'donut': 'food',
        'carrot': 'food',
        'broccoli': 'food',
        'hot dog': 'food',
        'pizza': 'food',
        # Everything else maps to 'unknown'
    }

    def __init__(self):
        super().__init__('trt_detection_node')

        # Parameters
        self.declare_parameter('engine_path', '')
        self.declare_parameter('confidence_threshold', 0.5)
        self.declare_parameter('image_size', 640)

        engine_path = self.get_parameter('engine_path').value
        self.conf_threshold = self.get_parameter('confidence_threshold').value
        self.img_size = self.get_parameter('image_size').value

        self.bridge = CvBridge()
        self.model = None

        # Try to load TensorRT engine
        if not YOLO_AVAILABLE:
            self.get_logger().error(
                'ultralytics not installed! Run: pip install ultralytics'
            )
            return

        # Find engine file
        if engine_path and os.path.isfile(engine_path):
            model_file = engine_path
        else:
            # Try default location
            default_path = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                'model', 'best.engine'
            )
            model_file = default_path

        if os.path.isfile(model_file):
            try:
                self.model = YOLO(model_file, task='detect')
                self.get_logger().info(
                    f'✅ Loaded TensorRT engine: {model_file}'
                )
            except Exception as e:
                self.get_logger().error(f'Failed to load TensorRT engine: {e}')
                self.get_logger().warning(
                    'Falling back — please ensure the engine was exported '
                    'on this GPU. TensorRT engines are GPU-specific.'
                )
        else:
            self.get_logger().error(
                f'TensorRT engine not found at {model_file}. '
                'Export with: bash training/export_tensorrt.sh'
            )
            return

        # Subscriber
        self.image_sub = self.create_subscription(
            Image,
            '/camera/image_raw',
            self.image_callback,
            10,
        )

        # Publisher
        if WasteDetection is not None:
            self.detection_pub = self.create_publisher(
                WasteDetection,
                '/detected_objects',
                10,
            )
        else:
            self.detection_pub = None
            self.get_logger().error('waste_interfaces not found!')

        self.get_logger().info(
            'TensorRT Detection Node started '
            f'(conf={self.conf_threshold}, size={self.img_size})'
        )

    def image_callback(self, msg):
        """Process incoming camera image through TensorRT engine."""
        if self.model is None or self.detection_pub is None:
            return

        try:
            cv_image = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
        except Exception as e:
            self.get_logger().error(f'cv_bridge error: {e}')
            return

        # Run TensorRT inference (same API as PyTorch via Ultralytics)
        try:
            results = self.model(
                cv_image, imgsz=self.img_size, conf=self.conf_threshold
            )
        except Exception as e:
            self.get_logger().error(f'TensorRT inference error: {e}')
            return

        # Process detections
        for result in results:
            if result.boxes is None or len(result.boxes) == 0:
                continue

            for box in result.boxes:
                class_id = int(box.cls[0])
                confidence = float(box.conf[0])
                class_name = result.names.get(class_id, 'unknown').lower()

                waste_type = self.LABEL_MAP.get(class_name, 'unknown')

                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)

                det_msg = WasteDetection()
                det_msg.header = msg.header
                det_msg.waste_type = waste_type
                det_msg.confidence = confidence
                det_msg.bbox_x = int(x1)
                det_msg.bbox_y = int(y1)
                det_msg.bbox_width = int(x2 - x1)
                det_msg.bbox_height = int(y2 - y1)

                self.detection_pub.publish(det_msg)

                self.get_logger().info(
                    f'[TRT] Detected: {class_name} → {waste_type} '
                    f'(conf: {confidence:.2f})'
                )


def main(args=None):
    rclpy.init(args=args)
    node = TrtDetectionNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
