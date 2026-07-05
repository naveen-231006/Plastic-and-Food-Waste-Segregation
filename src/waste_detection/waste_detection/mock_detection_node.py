#!/usr/bin/env python3
"""
Mock Waste Detection Node

Simulates YOLO detection by publishing random detections on a timer.
Works WITHOUT camera images — suitable for testing on machines without
GPU rendering in Gazebo.

Also subscribes to camera images and does color-based detection when
images are available.
"""

import random

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image

try:
    from cv_bridge import CvBridge
    CVBRIDGE_AVAILABLE = True
except ImportError:
    CVBRIDGE_AVAILABLE = False

try:
    import cv2
    import numpy as np
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False

try:
    from waste_interfaces.msg import WasteDetection
except ImportError:
    WasteDetection = None


class MockDetectionNode(Node):
    """Mock detection node for testing the pipeline without YOLO."""

    WASTE_TYPES = ['plastic', 'food', 'unknown']
    WASTE_WEIGHTS = [0.4, 0.4, 0.2]  # Probability distribution

    def __init__(self):
        super().__init__('mock_detection_node')

        self.declare_parameter('detection_rate', 1.0)  # detections per second max
        self.declare_parameter('image_topic', '/camera/image_raw')
        self.detection_rate = self.get_parameter('detection_rate').value
        image_topic = self.get_parameter('image_topic').value

        self.bridge = CvBridge() if CVBRIDGE_AVAILABLE else None
        self.last_detection_time = self.get_clock().now()
        self.frame_count = 0
        self.has_received_image = False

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

        # Subscriber for camera images (optional)
        self.image_sub = self.create_subscription(
            Image,
            image_topic,
            self.image_callback,
            10,
        )

        # Timer-based fallback: publish detections every 3 seconds
        # even if no camera images arrive (common on laptops without GPU)
        self.timer = self.create_timer(3.0, self.timer_detection_callback)

        self.get_logger().info(
            'Mock Detection Node started (no YOLO model required)'
        )

    def image_callback(self, msg):
        """Process image — detect objects via simple color thresholding."""
        if self.detection_pub is None:
            return

        self.has_received_image = True

        # Rate limiting
        current_time = self.get_clock().now()
        elapsed = (current_time - self.last_detection_time).nanoseconds / 1e9
        if elapsed < (1.0 / self.detection_rate):
            return

        self.frame_count += 1

        if self.bridge and CV2_AVAILABLE:
            try:
                cv_image = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
                detected = self._detect_by_color(cv_image)
                if detected:
                    waste_type, bbox, confidence = detected
                    self._publish_detection(msg.header, waste_type, confidence, bbox)
                    return
            except Exception as e:
                self.get_logger().debug(f'cv_bridge error: {e}')

        # Fallback: random detection
        self._publish_random_detection(msg.header)

    def timer_detection_callback(self):
        """Publish detections on timer when no camera images arrive."""
        if self.detection_pub is None:
            return

        # Skip if we're getting real images
        if self.has_received_image:
            return

        from builtin_interfaces.msg import Time
        from std_msgs.msg import Header
        header = Header()
        header.stamp = self.get_clock().now().to_msg()
        header.frame_id = 'camera_link'

        self._publish_random_detection(header)

    def _publish_detection(self, header, waste_type, confidence, bbox):
        """Publish a detection message."""
        det_msg = WasteDetection()
        det_msg.header = header
        det_msg.waste_type = waste_type
        det_msg.confidence = confidence
        det_msg.bbox_x = bbox[0]
        det_msg.bbox_y = bbox[1]
        det_msg.bbox_width = bbox[2]
        det_msg.bbox_height = bbox[3]

        self.detection_pub.publish(det_msg)
        self.last_detection_time = self.get_clock().now()

        self.get_logger().info(
            f'[MOCK] Detected: {waste_type} (conf: {confidence:.2f}) '
            f'at ({bbox[0]}, {bbox[1]})'
        )

    def _publish_random_detection(self, header):
        """Publish a random detection."""
        waste_type = random.choices(
            self.WASTE_TYPES, weights=self.WASTE_WEIGHTS, k=1
        )[0]

        confidence = random.uniform(0.5, 0.95)
        bbox = (
            random.randint(100, 400),
            random.randint(100, 300),
            random.randint(50, 150),
            random.randint(50, 150),
        )

        self._publish_detection(header, waste_type, confidence, bbox)

    def _detect_by_color(self, image):
        """Simple color-based object detection using HSV thresholding."""
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        h, w = image.shape[:2]

        # Look for non-grey/non-white objects (potential waste items)
        lower_sat = np.array([0, 40, 40])
        upper_sat = np.array([180, 255, 255])
        mask = cv2.inRange(hsv, lower_sat, upper_sat)

        # Find contours
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        if not contours:
            return None

        # Get the largest contour
        largest = max(contours, key=cv2.contourArea)
        area = cv2.contourArea(largest)

        # Minimum area threshold (filter noise)
        if area < 500:
            return None

        # Get bounding box
        x, y, bw, bh = cv2.boundingRect(largest)

        # Determine waste type based on dominant color in the ROI
        roi_hsv = hsv[y:y+bh, x:x+bw]
        mean_hue = np.mean(roi_hsv[:, :, 0])

        if mean_hue < 15 or mean_hue > 165:
            waste_type = 'food'
        elif 15 <= mean_hue < 35:
            waste_type = 'food'
        elif 90 <= mean_hue < 130:
            waste_type = 'plastic'
        else:
            waste_type = random.choices(
                self.WASTE_TYPES, weights=self.WASTE_WEIGHTS, k=1
            )[0]

        confidence = min(0.5 + (area / (h * w)) * 5.0, 0.95)

        return waste_type, (x, y, bw, bh), confidence


def main(args=None):
    rclpy.init(args=args)
    node = MockDetectionNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
