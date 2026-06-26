#!/usr/bin/env python3
"""
Waste Spawner Node — Periodically spawns waste objects onto the conveyor belt.

Objects are spawned at one end of the conveyor with an initial velocity to
simulate belt movement. Uses a mix of Gazebo Fuel models (Apple, Banana, Orange)
and local custom models (plastic_bottle, plastic_cup, food_box, paper, unknown_object).
"""

import random
import subprocess
import math

import rclpy
from rclpy.node import Node


class WasteSpawnerNode(Node):
    """Spawns random waste objects on the conveyor belt at regular intervals."""

    # Waste object definitions: (name, sdf_or_fuel_uri, category)
    WASTE_OBJECTS = [
        # Gazebo Fuel models
        {
            'name': 'apple',
            'fuel_uri': 'https://fuel.gazebosim.org/1.0/OpenRobotics/models/Apple',
            'category': 'food',
        },
        {
            'name': 'banana',
            'fuel_uri': 'https://fuel.gazebosim.org/1.0/OpenRobotics/models/Banana',
            'category': 'food',
        },
        {
            'name': 'orange',
            'fuel_uri': 'https://fuel.gazebosim.org/1.0/OpenRobotics/models/Orange',
            'category': 'food',
        },
        # Local models (relative to GZ_SIM_RESOURCE_PATH)
        {
            'name': 'plastic_bottle',
            'local_model': 'plastic_bottle',
            'category': 'plastic',
        },
        {
            'name': 'plastic_cup',
            'local_model': 'plastic_cup',
            'category': 'plastic',
        },
        {
            'name': 'food_box',
            'local_model': 'food_box',
            'category': 'food',
        },
        {
            'name': 'paper',
            'local_model': 'paper',
            'category': 'unknown',
        },
        {
            'name': 'unknown_object',
            'local_model': 'unknown_object',
            'category': 'unknown',
        },
    ]

    def __init__(self):
        super().__init__('waste_spawner_node')

        # Parameters
        self.declare_parameter('spawn_rate', 5.0)  # seconds between spawns
        self.declare_parameter('conveyor_speed', 0.3)  # m/s along X axis
        self.declare_parameter('spawn_x', -0.8)  # spawn position X (start of conveyor)
        self.declare_parameter('spawn_z', 0.7)  # spawn height (above conveyor)
        self.declare_parameter('world_name', 'waste_sorting_world')

        self.spawn_rate = self.get_parameter('spawn_rate').value
        self.conveyor_speed = self.get_parameter('conveyor_speed').value
        self.spawn_x = self.get_parameter('spawn_x').value
        self.spawn_z = self.get_parameter('spawn_z').value
        self.world_name = self.get_parameter('world_name').value

        self.spawn_count = 0
        self.spawned_objects = []

        # Timer for periodic spawning
        self.spawn_timer = self.create_timer(self.spawn_rate, self.spawn_waste_callback)

        # Timer for cleanup (remove objects that have passed the conveyor)
        self.cleanup_timer = self.create_timer(15.0, self.cleanup_callback)

        self.get_logger().info(
            f'Waste Spawner started — spawning every {self.spawn_rate}s'
        )

    def spawn_waste_callback(self):
        """Spawn a random waste object on the conveyor."""
        obj_def = random.choice(self.WASTE_OBJECTS)
        self.spawn_count += 1
        instance_name = f"{obj_def['name']}_{self.spawn_count}"

        # Random Y offset within conveyor width (±0.1m from center)
        y_offset = random.uniform(-0.1, 0.1)

        # Random Z rotation for variety
        yaw = random.uniform(0, 2 * math.pi)

        # Build the SDF string for the spawn service
        if 'fuel_uri' in obj_def:
            sdf_string = self._create_fuel_sdf(instance_name, obj_def['fuel_uri'],
                                                self.spawn_x, y_offset, self.spawn_z, yaw)
        else:
            sdf_string = self._create_local_sdf(instance_name, obj_def['local_model'],
                                                 self.spawn_x, y_offset, self.spawn_z, yaw)

        # Use gz service to spawn
        try:
            cmd = [
                'gz', 'service', '-s',
                f'/world/{self.world_name}/create',
                '--reqtype', 'gz.msgs.EntityFactory',
                '--reptype', 'gz.msgs.Boolean',
                '--timeout', '3000',
                '--req', sdf_string,
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)

            if result.returncode == 0:
                self.get_logger().info(
                    f'Spawned: {instance_name} ({obj_def["category"]}) at '
                    f'x={self.spawn_x:.2f}, y={y_offset:.2f}'
                )
                self.spawned_objects.append(instance_name)
            else:
                self.get_logger().warn(
                    f'Failed to spawn {instance_name}: {result.stderr}'
                )
        except subprocess.TimeoutExpired:
            self.get_logger().warn(f'Spawn timeout for {instance_name}')
        except Exception as e:
            self.get_logger().error(f'Spawn error: {e}')

    def _create_fuel_sdf(self, name, fuel_uri, x, y, z, yaw):
        """Create an EntityFactory request string for a Fuel model."""
        return (
            f'sdf: "'
            f'<sdf version=\\"1.8\\">'
            f'<include>'
            f'<uri>{fuel_uri}</uri>'
            f'<name>{name}</name>'
            f'<pose>{x} {y} {z} 0 0 {yaw}</pose>'
            f'</include>'
            f'</sdf>"'
            f' name: "{name}"'
        )

    def _create_local_sdf(self, name, model_name, x, y, z, yaw):
        """Create an EntityFactory request string for a local model."""
        return (
            f'sdf: "'
            f'<sdf version=\\"1.8\\">'
            f'<include>'
            f'<uri>model://{model_name}</uri>'
            f'<name>{name}</name>'
            f'<pose>{x} {y} {z} 0 0 {yaw}</pose>'
            f'</include>'
            f'</sdf>"'
            f' name: "{name}"'
        )

    def cleanup_callback(self):
        """Remove objects that have traveled past the conveyor end."""
        if len(self.spawned_objects) > 10:
            # Remove the oldest objects to prevent buildup
            objects_to_remove = self.spawned_objects[:5]
            self.spawned_objects = self.spawned_objects[5:]

            for obj_name in objects_to_remove:
                try:
                    cmd = [
                        'gz', 'service', '-s',
                        f'/world/{self.world_name}/remove',
                        '--reqtype', 'gz.msgs.Entity',
                        '--reptype', 'gz.msgs.Boolean',
                        '--timeout', '2000',
                        '--req', f'name: "{obj_name}" type: MODEL',
                    ]
                    subprocess.run(cmd, capture_output=True, text=True, timeout=3)
                    self.get_logger().debug(f'Removed: {obj_name}')
                except Exception:
                    pass


def main(args=None):
    rclpy.init(args=args)
    node = WasteSpawnerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
