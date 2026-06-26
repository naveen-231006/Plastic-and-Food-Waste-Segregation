#!/usr/bin/env python3
"""
Mock Waste Detection Node

A testing fallback that simulates YOLO detection by using simple
OpenCV color thresholding and assigning random waste categories.
This allows the full pipeline to work without a trained model.
"""

import random

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge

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
        self.detection_rate = self.get_parameter('detection_rate').value

        self.bridge = CvBridge()
        self.last_detection_time = self.get_clock().now()
        self.frame_count = 0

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
            'Mock Detection Node started (no YOLO model required)'
        )

    def image_callback(self, msg):
        """Process image — detect objects via simple color thresholding."""
        if self.detection_pub is None:
            return

        # Rate limiting
        current_time = self.get_clock().now()
        elapsed = (current_time - self.last_detection_time).nanoseconds / 1e9
        if elapsed < (1.0 / self.detection_rate):
            return

        self.frame_count += 1

        try:
            cv_image = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
        except Exception as e:
            self.get_logger().error(f'cv_bridge error: {e}')
            return

        if not CV2_AVAILABLE:
            # Without OpenCV, just publish random detections periodically
            self._publish_random_detection(msg)
            return

        # Simple object detection via color analysis
        detected = self._detect_by_color(cv_image)

        if detected:
            waste_type, bbox, confidence = detected

            det_msg = WasteDetection()
            det_msg.header = msg.header
            det_msg.waste_type = waste_type
            det_msg.confidence = confidence
            det_msg.bbox_x = bbox[0]
            det_msg.bbox_y = bbox[1]
            det_msg.bbox_width = bbox[2]
            det_msg.bbox_height = bbox[3]

            self.detection_pub.publish(det_msg)
            self.last_detection_time = current_time

            self.get_logger().info(
                f'[MOCK] Detected: {waste_type} (conf: {confidence:.2f}) '
                f'at ({bbox[0]}, {bbox[1]})'
            )

    def _detect_by_color(self, image):
        """Simple color-based object detection using HSV thresholding."""
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        h, w = image.shape[:2]

        # Look for non-grey/non-white objects (potential waste items)
        # Mask out the background (conveyor is grey)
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
            # Red-ish → could be apple, food
            waste_type = 'food'
        elif 15 <= mean_hue < 35:
            # Yellow/Orange → banana, orange, food
            waste_type = 'food'
        elif 90 <= mean_hue < 130:
            # Blue → plastic bottle/cup
            waste_type = 'plastic'
        else:
            # Assign randomly
            waste_type = random.choices(
                self.WASTE_TYPES, weights=self.WASTE_WEIGHTS, k=1
            )[0]

        confidence = min(0.5 + (area / (h * w)) * 5.0, 0.95)

        return waste_type, (x, y, bw, bh), confidence

    def _publish_random_detection(self, msg):
        """Publish a random detection when OpenCV is not available."""
        waste_type = random.choices(
            self.WASTE_TYPES, weights=self.WASTE_WEIGHTS, k=1
        )[0]

        det_msg = WasteDetection()
        det_msg.header = msg.header
        det_msg.waste_type = waste_type
        det_msg.confidence = random.uniform(0.5, 0.95)
        det_msg.bbox_x = random.randint(100, 400)
        det_msg.bbox_y = random.randint(100, 300)
        det_msg.bbox_width = random.randint(50, 150)
        det_msg.bbox_height = random.randint(50, 150)

        self.detection_pub.publish(det_msg)
        self.last_detection_time = self.get_clock().now()

        self.get_logger().info(
            f'[MOCK-RANDOM] Detected: {waste_type} '
            f'(conf: {det_msg.confidence:.2f})'
        )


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
