#!/usr/bin/env python3
"""
YOLOv11 Waste Detection Node

Subscribes to /camera/image_raw, runs YOLOv11 inference, and publishes
classified waste type to /detected_objects.

If the model file (best.pt) is not found, falls back to mock detection
with a warning.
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


class YoloDetectionNode(Node):
    """ROS2 node that runs YOLOv11 inference on camera images."""

    # Map YOLO class names to waste categories
    # Supports: Roboflow garbage-classification-3 (6 classes)
    #           COCO default classes, and custom-trained models
    LABEL_MAP = {
        # === Roboflow garbage-classification-3 classes ===
        'plastic': 'plastic',
        'glass': 'plastic',       # recyclable → plastic bin
        'metal': 'plastic',       # recyclable → plastic bin
        'biodegradable': 'food',  # organic → food bin
        'cardboard': 'unknown',   # general waste
        'paper': 'unknown',       # general waste
        # === COCO default class mappings ===
        'bottle': 'plastic',
        'plastic_bottle': 'plastic',
        'cup': 'plastic',
        'plastic_cup': 'plastic',
        'plastic_bag': 'plastic',
        'can': 'plastic',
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
        super().__init__('yolo_detection_node')

        # Parameters
        self.declare_parameter('model_path', '')
        self.declare_parameter('confidence_threshold', 0.5)
        self.declare_parameter('image_size', 640)

        model_path = self.get_parameter('model_path').value
        self.conf_threshold = self.get_parameter('confidence_threshold').value
        self.img_size = self.get_parameter('image_size').value

        self.bridge = CvBridge()
        self.model = None

        # Try to load YOLO model
        if not YOLO_AVAILABLE:
            self.get_logger().error(
                'ultralytics not installed! Run: pip install ultralytics'
            )
            self.get_logger().warning('Running in MOCK mode (no YOLO inference)')
        elif model_path and os.path.isfile(model_path):
            self.model = YOLO(model_path)
            self.get_logger().info(f'Loaded YOLO model from: {model_path}')
        else:
            # Try default location
            default_path = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                'model', 'best.pt'
            )
            if os.path.isfile(default_path):
                self.model = YOLO(default_path)
                self.get_logger().info(f'Loaded YOLO model from: {default_path}')
            else:
                self.get_logger().warning(
                    f'No model found at {model_path or default_path}. '
                    'Running in MOCK mode. Place best.pt in the model/ directory.'
                )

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

        self.get_logger().info('YOLO Detection Node started')

    def image_callback(self, msg):
        """Process incoming camera image through YOLO."""
        if self.model is None or self.detection_pub is None:
            return

        try:
            # Convert ROS Image to OpenCV
            cv_image = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
        except Exception as e:
            self.get_logger().error(f'cv_bridge error: {e}')
            return

        # Run YOLO inference
        try:
            results = self.model(cv_image, imgsz=self.img_size, conf=self.conf_threshold)
        except Exception as e:
            self.get_logger().error(f'YOLO inference error: {e}')
            return

        # Process detections
        for result in results:
            if result.boxes is None or len(result.boxes) == 0:
                continue

            for box in result.boxes:
                # Get class name and confidence
                class_id = int(box.cls[0])
                confidence = float(box.conf[0])
                class_name = result.names.get(class_id, 'unknown').lower()

                # Map to waste category
                waste_type = self.LABEL_MAP.get(class_name, 'unknown')

                # Get bounding box (xyxy format)
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)

                # Create and publish detection message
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
                    f'Detected: {class_name} → {waste_type} '
                    f'(conf: {confidence:.2f})'
                )

    def classify_waste(self, class_name):
        """Map a YOLO class name to a waste category."""
        return self.LABEL_MAP.get(class_name.lower(), 'unknown')


def main(args=None):
    rclpy.init(args=args)
    node = YoloDetectionNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
