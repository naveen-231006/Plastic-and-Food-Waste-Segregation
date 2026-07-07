#!/usr/bin/env python3
"""
Sensor Fusion Node — Multi-Camera + Weight Fusion

NOVELTY: Combines detections from two cameras (top + side) and a load cell
weight sensor to make robust, high-confidence sorting decisions.

Dual Camera Fusion:
  - Top camera sees the object from above (good for flat objects)
  - Side camera sees from the side (catches stacked/hidden objects)
  - Confidence-weighted voting determines final classification

Weight Fusion:
  - YOLO says "plastic bottle" → expected weight: 30-60g
  - Measured weight: 700g → anomaly detected
  - Decision: Reject bin (filled with liquid, not recyclable as-is)

Pipeline:
  Top Camera ─┐
              ├→ AI Fusion → Weight Check → Final Decision
  Side Camera ┘         ↑
                    Load Cell
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import Float64

try:
    from waste_interfaces.msg import WasteDetection, FusedDetection, WeightMeasurement
except ImportError:
    WasteDetection = None
    FusedDetection = None
    WeightMeasurement = None


class SensorFusionNode(Node):
    """Fuses dual-camera detections with weight measurement for robust sorting."""

    # Expected weight ranges for each waste type (grams)
    WEIGHT_PROFILES = {
        'plastic': {
            'bottle': {'min': 10.0, 'max': 60.0, 'label': 'plastic_bottle'},
            'cup': {'min': 5.0, 'max': 30.0, 'label': 'plastic_cup'},
            'default': {'min': 5.0, 'max': 100.0, 'label': 'plastic'},
        },
        'food': {
            'apple': {'min': 150.0, 'max': 350.0, 'label': 'apple'},
            'banana': {'min': 100.0, 'max': 200.0, 'label': 'banana'},
            'orange': {'min': 150.0, 'max': 300.0, 'label': 'orange'},
            'default': {'min': 50.0, 'max': 500.0, 'label': 'food'},
        },
        'unknown': {
            'default': {'min': 0.0, 'max': 1000.0, 'label': 'unknown'},
        },
    }

    # Weight anomaly thresholds — if actual weight exceeds expected max by
    # this factor, the object is flagged as anomalous
    ANOMALY_FACTOR = 3.0

    def __init__(self):
        super().__init__('sensor_fusion_node')

        # Parameters
        self.declare_parameter('fusion_weight_top', 0.6)  # Trust top camera more
        self.declare_parameter('fusion_weight_side', 0.4)
        self.declare_parameter('weight_enabled', True)
        self.declare_parameter('confidence_threshold', 0.4)

        self.w_top = self.get_parameter('fusion_weight_top').value
        self.w_side = self.get_parameter('fusion_weight_side').value
        self.weight_enabled = self.get_parameter('weight_enabled').value
        self.conf_threshold = self.get_parameter('confidence_threshold').value

        # Latest detections from each camera
        self.top_detection = None
        self.side_detection = None
        self.latest_weight = None

        # Subscribers
        if WasteDetection is not None:
            self.top_det_sub = self.create_subscription(
                WasteDetection,
                '/top_camera/detected_objects',
                self.top_detection_callback,
                10,
            )
            self.side_det_sub = self.create_subscription(
                WasteDetection,
                '/side_camera/detected_objects',
                self.side_detection_callback,
                10,
            )

        if WeightMeasurement is not None:
            self.weight_sub = self.create_subscription(
                WeightMeasurement,
                '/load_cell/weight',
                self.weight_callback,
                10,
            )

        # Publisher
        if FusedDetection is not None:
            self.fused_pub = self.create_publisher(
                FusedDetection,
                '/fused_detection',
                10,
            )
        else:
            self.fused_pub = None

        # Periodic fusion timer (runs fusion at 2 Hz)
        self.fusion_timer = self.create_timer(0.5, self.run_fusion)

        self.get_logger().info(
            f'Sensor Fusion Node started '
            f'(top_weight={self.w_top}, side_weight={self.w_side}, '
            f'weight_sensor={"ON" if self.weight_enabled else "OFF"})'
        )

    def top_detection_callback(self, msg):
        """Store latest top camera detection."""
        self.top_detection = msg

    def side_detection_callback(self, msg):
        """Store latest side camera detection."""
        self.side_detection = msg

    def weight_callback(self, msg):
        """Store latest weight measurement."""
        self.latest_weight = msg

    def run_fusion(self):
        """Fuse detections from both cameras and weight sensor."""
        if self.fused_pub is None:
            return

        try:
            # Need at least one camera detection
            if self.top_detection is None and self.side_detection is None:
                return

            # ── Step 1: Dual Camera Fusion ──
            fused_type, fused_conf, top_conf, side_conf = self._fuse_cameras(
                self.top_detection, self.side_detection
            )

            if fused_conf < self.conf_threshold:
                return

            # ── Step 2: Weight Anomaly Check ──
            measured_weight = 0.0
            expected_weight = 0.0
            weight_anomaly = False
            final_decision = self._type_to_bin(fused_type)

            if self.weight_enabled and self.latest_weight is not None:
                measured_weight = self.latest_weight.weight_grams
                expected_weight = self._get_expected_weight(fused_type)
                weight_anomaly = self._check_weight_anomaly(
                    fused_type, measured_weight
                )

                if weight_anomaly:
                    final_decision = 'reject_bin'
                    self.get_logger().warning(
                        f'⚠ WEIGHT ANOMALY: {fused_type} weighs {measured_weight:.0f}g '
                        f'(expected max: {expected_weight:.0f}g) → REJECT BIN'
                    )
                    # Reduce confidence when weight doesn't match
                    fused_conf *= 0.7

            # ── Step 3: Publish Fused Detection ──
            fused_msg = FusedDetection()
            fused_msg.header.stamp = self.get_clock().now().to_msg()
            fused_msg.header.frame_id = 'base_link'

            # Vision data
            fused_msg.waste_type = fused_type
            fused_msg.vision_confidence = fused_conf

            # Top camera
            fused_msg.top_camera_confidence = top_conf
            if self.top_detection:
                fused_msg.top_bbox_x = self.top_detection.bbox_x
                fused_msg.top_bbox_y = self.top_detection.bbox_y
                fused_msg.top_bbox_width = self.top_detection.bbox_width
                fused_msg.top_bbox_height = self.top_detection.bbox_height

            # Side camera
            fused_msg.side_camera_confidence = side_conf
            if self.side_detection:
                fused_msg.side_bbox_x = self.side_detection.bbox_x
                fused_msg.side_bbox_y = self.side_detection.bbox_y
                fused_msg.side_bbox_width = self.side_detection.bbox_width
                fused_msg.side_bbox_height = self.side_detection.bbox_height

            # Weight data
            fused_msg.measured_weight = measured_weight
            fused_msg.expected_weight = expected_weight
            fused_msg.weight_anomaly = weight_anomaly

            # Final decision
            fused_msg.final_decision = final_decision
            fused_msg.fusion_confidence = fused_conf

            self.fused_pub.publish(fused_msg)

            self.get_logger().info(
                f'FUSED: {fused_type} → {final_decision} '
                f'(vision: {fused_conf:.2f}, '
                f'weight: {measured_weight:.0f}g, '
                f'anomaly: {weight_anomaly})'
            )
        except Exception as e:
            self.get_logger().error(f"EXCEPTION IN RUN_FUSION: {e}")
            import traceback
            self.get_logger().error(traceback.format_exc())

    def _fuse_cameras(self, top_det, side_det):
        """
        Fuse detections from top and side cameras using
        confidence-weighted voting.

        Returns: (waste_type, fused_confidence, top_conf, side_conf)
        """
        top_conf = 0.0
        side_conf = 0.0
        top_type = 'unknown'
        side_type = 'unknown'

        if top_det is not None:
            top_conf = top_det.confidence
            top_type = top_det.waste_type

        if side_det is not None:
            side_conf = side_det.confidence
            side_type = side_det.waste_type

        # Case 1: Both cameras agree
        if top_type == side_type:
            fused_conf = (self.w_top * top_conf + self.w_side * side_conf)
            return top_type, min(fused_conf * 1.2, 1.0), top_conf, side_conf

        # Case 2: Cameras disagree — trust the higher-weighted one
        top_score = self.w_top * top_conf
        side_score = self.w_side * side_conf

        if top_score >= side_score:
            # Top camera wins, but penalize confidence due to disagreement
            return top_type, top_score * 0.85, top_conf, side_conf
        else:
            # Side camera wins (helps with occluded/stacked objects)
            return side_type, side_score * 0.85, top_conf, side_conf

    def _get_expected_weight(self, waste_type):
        """Get the expected max weight for a waste type."""
        profiles = self.WEIGHT_PROFILES.get(waste_type, {})
        default = profiles.get('default', {'max': 1000.0})
        return default['max']

    def _check_weight_anomaly(self, waste_type, measured_weight):
        """Check if measured weight is anomalous for the detected type."""
        expected_max = self._get_expected_weight(waste_type)
        return measured_weight > (expected_max * self.ANOMALY_FACTOR)

    def _type_to_bin(self, waste_type):
        """Map waste type to bin decision."""
        mapping = {
            'plastic': 'plastic_bin',
            'food': 'food_bin',
            'unknown': 'unknown',
        }
        return mapping.get(waste_type, 'unknown')


def main(args=None):
    rclpy.init(args=args)
    node = SensorFusionNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
