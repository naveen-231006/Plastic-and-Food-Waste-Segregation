#!/usr/bin/env python3
"""
Waste Sorting Controller Node

Supports two input modes:
1. Legacy: Subscribes to /detected_objects (WasteDetection)
2. Fused:  Subscribes to /fused_detection (FusedDetection) — uses multi-camera
           + weight fusion for more accurate sorting with reject bin support

Decision logic:
  "plastic"    → servo_angle = -1.2  (flap left  → plastic bin)
  "food"       → servo_angle =  1.2  (flap right → food bin)
  "unknown"    → servo_angle =  0.0  (neutral / straight through)
  "reject_bin" → servo_angle =  0.0  (neutral → falls straight to reject bin)

After a configurable delay, the flap resets to neutral position.
"""

import math

import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64MultiArray

try:
    from waste_interfaces.msg import WasteDetection
except ImportError:
    WasteDetection = None

try:
    from waste_interfaces.msg import FusedDetection
except ImportError:
    FusedDetection = None


class SortingNode(Node):
    """Controls the servo flap based on waste detection or fused detection."""

    # Servo angles for each decision (radians)
    ANGLES = {
        'plastic': -1.2,       # ~69° left → plastic bin
        'plastic_bin': -1.2,
        'food': 1.2,           # ~69° right → food bin
        'food_bin': 1.2,
        'unknown': 0.0,        # neutral / straight through → reject bin
        'reject_bin': 0.0,     # straight through → reject bin (weight anomaly)
    }
    NEUTRAL_ANGLE = 0.0

    def __init__(self):
        super().__init__('sorting_node')

        # Parameters
        self.declare_parameter('reset_delay', 2.0)
        self.declare_parameter('servo_topic', '/servo_position_controller/commands')
        self.declare_parameter('use_fusion', True)

        self.reset_delay = self.get_parameter('reset_delay').value
        servo_topic = self.get_parameter('servo_topic').value
        self.use_fusion = self.get_parameter('use_fusion').value

        self.current_angle = self.NEUTRAL_ANGLE
        self.reset_timer = None
        self.is_sorting = False
        self.sort_count = {
            'plastic': 0, 'food': 0, 'unknown': 0, 'rejected': 0
        }

        # Subscribe to fused detection (novelty: multi-camera + weight)
        if self.use_fusion and FusedDetection is not None:
            self.fused_sub = self.create_subscription(
                FusedDetection,
                '/fused_detection',
                self.fused_detection_callback,
                10,
            )
            self.get_logger().info('Listening to /fused_detection (fusion mode)')

        # Also subscribe to legacy single-camera detection as fallback
        if WasteDetection is not None:
            self.detection_sub = self.create_subscription(
                WasteDetection,
                '/detected_objects',
                self.detection_callback,
                10,
            )

        # Publisher
        self.servo_pub = self.create_publisher(
            Float64MultiArray,
            servo_topic,
            10,
        )

        # Start at neutral
        self._set_servo_angle(self.NEUTRAL_ANGLE)
        self.get_logger().info(
            f'Sorting Controller started '
            f'(fusion={"ON" if self.use_fusion else "OFF"})'
        )

    def fused_detection_callback(self, msg):
        """Handle fused detection with weight anomaly awareness."""
        decision = msg.final_decision
        confidence = msg.fusion_confidence

        if confidence < 0.3:
            return
        if self.is_sorting:
            return

        # Log weight info
        weight_info = ''
        if msg.weight_anomaly:
            weight_info = (
                f' ⚠ WEIGHT ANOMALY: {msg.measured_weight:.0f}g '
                f'(expected <{msg.expected_weight:.0f}g)'
            )

        target_angle = self.ANGLES.get(decision, self.NEUTRAL_ANGLE)

        self.get_logger().info(
            f'FUSED SORT: {msg.waste_type} → {decision} '
            f'(conf: {confidence:.2f}, '
            f'top: {msg.top_camera_confidence:.2f}, '
            f'side: {msg.side_camera_confidence:.2f})'
            f'{weight_info}'
        )

        self.is_sorting = True
        self._set_servo_angle(target_angle)

        # Update counts
        if decision == 'reject_bin':
            self.sort_count['rejected'] += 1
        elif 'plastic' in decision:
            self.sort_count['plastic'] += 1
        elif 'food' in decision:
            self.sort_count['food'] += 1
        else:
            self.sort_count['unknown'] += 1

        self._log_totals()
        self._schedule_reset()

    def detection_callback(self, msg):
        """Handle legacy single-camera detection (fallback)."""
        # Skip if fusion is active and providing data
        if self.use_fusion and FusedDetection is not None:
            return

        waste_type = msg.waste_type
        confidence = msg.confidence

        if confidence < 0.3:
            return
        if self.is_sorting:
            return

        target_angle = self.ANGLES.get(waste_type, self.NEUTRAL_ANGLE)

        self.get_logger().info(
            f'SORTING: {waste_type} (conf: {confidence:.2f}) '
            f'→ servo angle: {math.degrees(target_angle):.1f}°'
        )

        self.is_sorting = True
        self._set_servo_angle(target_angle)

        if waste_type in self.sort_count:
            self.sort_count[waste_type] += 1

        self._log_totals()
        self._schedule_reset()

    def _log_totals(self):
        """Log sorting statistics."""
        total = sum(self.sort_count.values())
        self.get_logger().info(
            f'Totals — Plastic: {self.sort_count["plastic"]}, '
            f'Food: {self.sort_count["food"]}, '
            f'Unknown: {self.sort_count["unknown"]}, '
            f'Rejected: {self.sort_count["rejected"]} '
            f'(Total: {total})'
        )

    def _set_servo_angle(self, angle):
        """Publish servo position command."""
        msg = Float64MultiArray()
        msg.data = [float(angle)]
        self.servo_pub.publish(msg)
        self.current_angle = angle

    def _schedule_reset(self):
        """Schedule servo reset to neutral after delay."""
        if self.reset_timer is not None:
            self.reset_timer.cancel()
        self.reset_timer = self.create_timer(
            self.reset_delay,
            self._reset_servo,
        )

    def _reset_servo(self):
        """Reset the servo to neutral position after sorting."""
        self._set_servo_angle(self.NEUTRAL_ANGLE)
        self.is_sorting = False
        if self.reset_timer is not None:
            self.reset_timer.cancel()
            self.reset_timer = None


def main(args=None):
    rclpy.init(args=args)
    node = SortingNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
