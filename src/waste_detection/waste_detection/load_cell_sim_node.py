#!/usr/bin/env python3
"""
Load Cell Simulator Node

Simulates a load cell (weight sensor) on the conveyor belt.
In a real system, this would read from a physical load cell via ADC.
In Gazebo, we estimate weight from the contact sensor force data,
or simulate it based on the known mass of spawned objects.

Publishes: /load_cell/weight (WeightMeasurement)
"""

import random

import rclpy
from rclpy.node import Node

try:
    from waste_interfaces.msg import WeightMeasurement
except ImportError:
    WeightMeasurement = None


class LoadCellSimNode(Node):
    """Simulates a load cell by publishing weight based on spawned objects."""

    # Known masses of our waste objects (grams) — matches SDF inertial values
    OBJECT_MASSES = {
        'apple': 200.0,       # Fuel Apple model
        'banana': 120.0,      # Fuel Banana model
        'orange': 180.0,      # Fuel Orange model
        'plastic_bottle': 25.0,
        'plastic_cup': 15.0,
        'food_box': 100.0,
        'paper': 5.0,
        'unknown_object': 50.0,
    }

    # Expected weight ranges per category
    EXPECTED_RANGES = {
        'plastic': {'min': 5.0, 'max': 60.0},
        'food': {'min': 50.0, 'max': 500.0},
        'unknown': {'min': 0.0, 'max': 1000.0},
    }

    def __init__(self):
        super().__init__('load_cell_sim_node')

        self.declare_parameter('publish_rate', 5.0)  # Hz
        self.declare_parameter('noise_stddev', 2.0)  # grams of measurement noise
        self.declare_parameter('simulate_anomalies', True)
        self.declare_parameter('anomaly_probability', 0.15)  # 15% chance

        self.publish_rate = self.get_parameter('publish_rate').value
        self.noise_stddev = self.get_parameter('noise_stddev').value
        self.simulate_anomalies = self.get_parameter('simulate_anomalies').value
        self.anomaly_prob = self.get_parameter('anomaly_probability').value

        self.current_object = None
        self.current_weight = 0.0

        # Publisher
        if WeightMeasurement is not None:
            self.weight_pub = self.create_publisher(
                WeightMeasurement,
                '/load_cell/weight',
                10,
            )
        else:
            self.weight_pub = None
            self.get_logger().error('waste_interfaces not found!')

        # Subscribe to detections to know what object is on the load cell
        # (In a real system, the load cell is independent of vision)
        try:
            from waste_interfaces.msg import WasteDetection
            self.detection_sub = self.create_subscription(
                WasteDetection,
                '/detected_objects',
                self.detection_callback,
                10,
            )
        except ImportError:
            pass

        # Periodic publishing
        self.timer = self.create_timer(1.0 / self.publish_rate, self.publish_weight)

        self.get_logger().info(
            f'Load Cell Simulator started '
            f'(rate: {self.publish_rate}Hz, '
            f'anomaly_sim: {self.simulate_anomalies})'
        )

    def detection_callback(self, msg):
        """When an object is detected, simulate its weight."""
        waste_type = msg.waste_type

        # Pick a base weight from known objects
        base_weight = self._get_base_weight(waste_type)

        # Add measurement noise
        noise = random.gauss(0, self.noise_stddev)
        self.current_weight = max(0.0, base_weight + noise)

        # Occasionally simulate weight anomalies (e.g., filled bottle)
        if self.simulate_anomalies and random.random() < self.anomaly_prob:
            # Make the object much heavier than expected
            anomaly_multiplier = random.uniform(5.0, 15.0)
            self.current_weight = base_weight * anomaly_multiplier
            self.get_logger().info(
                f'🔬 Simulating anomaly: {waste_type} weighs '
                f'{self.current_weight:.0f}g (normal: ~{base_weight:.0f}g)'
            )

        self.current_object = waste_type

    def publish_weight(self):
        """Publish current weight measurement."""
        if self.weight_pub is None:
            return

        msg = WeightMeasurement()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'load_cell_link'
        msg.weight_grams = self.current_weight

        # Set expected threshold based on detected type
        if self.current_object:
            expected = self.EXPECTED_RANGES.get(
                self.current_object, {'max': 1000.0}
            )
            msg.weight_threshold = expected['max']
            msg.is_anomalous = self.current_weight > (expected['max'] * 3.0)
        else:
            msg.weight_threshold = 0.0
            msg.is_anomalous = False

        self.weight_pub.publish(msg)

    def _get_base_weight(self, waste_type):
        """Get a realistic base weight for a waste type."""
        # Try specific object masses first
        for obj_name, mass in self.OBJECT_MASSES.items():
            if waste_type in obj_name or obj_name in waste_type:
                return mass

        # Fall back to category ranges
        if waste_type == 'plastic':
            return random.uniform(10.0, 50.0)
        elif waste_type == 'food':
            return random.uniform(80.0, 300.0)
        else:
            return random.uniform(20.0, 200.0)


def main(args=None):
    rclpy.init(args=args)
    node = LoadCellSimNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
