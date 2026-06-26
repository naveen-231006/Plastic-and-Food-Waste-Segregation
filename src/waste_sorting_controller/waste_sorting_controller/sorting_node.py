#!/usr/bin/env python3
"""
Waste Sorting Controller Node

Subscribes to /detected_objects and commands the servo flap position
to divert waste into the correct bin.

Decision logic:
  "plastic" → servo_angle = -1.2  (flap left  → plastic bin)
  "food"    → servo_angle =  1.2  (flap right → food bin)
  "unknown" → servo_angle =  0.0  (neutral / center)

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


class SortingNode(Node):
    """Controls the servo flap based on waste detection results."""

    # Servo angles for each waste type (radians)
    ANGLES = {
        'plastic': -1.2,    # ~69° left → plastic bin
        'food': 1.2,        # ~69° right → food bin
        'unknown': 0.0,     # neutral / straight through
    }
    NEUTRAL_ANGLE = 0.0

    def __init__(self):
        super().__init__('sorting_node')

        # Parameters
        self.declare_parameter('reset_delay', 2.0)  # seconds to hold position
        self.declare_parameter('servo_topic', '/servo_position_controller/commands')

        self.reset_delay = self.get_parameter('reset_delay').value
        servo_topic = self.get_parameter('servo_topic').value

        self.current_angle = self.NEUTRAL_ANGLE
        self.reset_timer = None
        self.is_sorting = False
        self.sort_count = {'plastic': 0, 'food': 0, 'unknown': 0}

        # Subscriber
        if WasteDetection is not None:
            self.detection_sub = self.create_subscription(
                WasteDetection,
                '/detected_objects',
                self.detection_callback,
                10,
            )
        else:
            self.get_logger().error('waste_interfaces not found!')

        # Publisher — sends position commands to the servo controller
        self.servo_pub = self.create_publisher(
            Float64MultiArray,
            servo_topic,
            10,
        )

        # Start at neutral
        self._set_servo_angle(self.NEUTRAL_ANGLE)

        self.get_logger().info('Sorting Controller started — awaiting detections')

    def detection_callback(self, msg):
        """Handle incoming waste detection and command the servo."""
        waste_type = msg.waste_type
        confidence = msg.confidence

        # Only act on high-confidence detections
        if confidence < 0.3:
            self.get_logger().debug(
                f'Ignoring low-confidence detection: {waste_type} ({confidence:.2f})'
            )
            return

        # Don't interrupt an active sort
        if self.is_sorting:
            self.get_logger().debug('Sorting in progress — skipping detection')
            return

        # Get target angle
        target_angle = self.ANGLES.get(waste_type, self.NEUTRAL_ANGLE)

        self.get_logger().info(
            f'SORTING: {waste_type} (conf: {confidence:.2f}) '
            f'→ servo angle: {math.degrees(target_angle):.1f}°'
        )

        # Move servo
        self.is_sorting = True
        self._set_servo_angle(target_angle)

        # Update count
        if waste_type in self.sort_count:
            self.sort_count[waste_type] += 1
        total = sum(self.sort_count.values())
        self.get_logger().info(
            f'Sort totals — Plastic: {self.sort_count["plastic"]}, '
            f'Food: {self.sort_count["food"]}, '
            f'Unknown: {self.sort_count["unknown"]} '
            f'(Total: {total})'
        )

        # Schedule reset to neutral
        if self.reset_timer is not None:
            self.reset_timer.cancel()
        self.reset_timer = self.create_timer(
            self.reset_delay,
            self._reset_servo,
        )

    def _set_servo_angle(self, angle):
        """Publish servo position command."""
        msg = Float64MultiArray()
        msg.data = [float(angle)]
        self.servo_pub.publish(msg)
        self.current_angle = angle

    def _reset_servo(self):
        """Reset the servo to neutral position after sorting."""
        self._set_servo_angle(self.NEUTRAL_ANGLE)
        self.is_sorting = False
        self.get_logger().debug('Servo reset to neutral')

        # Cancel the one-shot timer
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
