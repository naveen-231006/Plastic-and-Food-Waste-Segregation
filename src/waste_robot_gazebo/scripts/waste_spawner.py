#!/usr/bin/env python3
"""
Waste Spawner Node — Spawns and moves waste objects on the conveyor belt.

Objects are spawned at one end and moved along the conveyor to simulate
belt motion. Uses local custom SDF models only (no internet required).
"""

import random
import subprocess
import math
import threading

import rclpy
from rclpy.node import Node


class WasteSpawnerNode(Node):
    """Spawns and moves waste objects on the conveyor belt."""

    # Local models only (no Fuel/internet needed)
    WASTE_OBJECTS = [
        {'name': 'plastic_bottle', 'local_model': 'plastic_bottle', 'category': 'plastic'},
        {'name': 'plastic_cup', 'local_model': 'plastic_cup', 'category': 'plastic'},
        {'name': 'food_box', 'local_model': 'food_box', 'category': 'food'},
        {'name': 'paper', 'local_model': 'paper', 'category': 'unknown'},
        {'name': 'unknown_object', 'local_model': 'unknown_object', 'category': 'unknown'},
    ]

    def __init__(self):
        super().__init__('waste_spawner_node')

        # Parameters
        self.declare_parameter('spawn_rate', 8.0)
        self.declare_parameter('conveyor_speed', 0.15)
        self.declare_parameter('spawn_x', -0.8)
        self.declare_parameter('spawn_z', 0.68)
        self.declare_parameter('world_name', 'waste_sorting_world')

        self.spawn_rate = self.get_parameter('spawn_rate').value
        self.conveyor_speed = self.get_parameter('conveyor_speed').value
        self.spawn_x = self.get_parameter('spawn_x').value
        self.spawn_z = self.get_parameter('spawn_z').value
        self.world_name = self.get_parameter('world_name').value

        self.spawn_count = 0
        # Track active objects: {'name': str, 'x': float, 'y': float, 'yaw': float}
        self.active_objects = []
        self.lock = threading.Lock()

        # Timer: spawn new objects
        self.spawn_timer = self.create_timer(self.spawn_rate, self.spawn_callback)

        # Timer: move objects along conveyor (10 Hz for smooth motion)
        self.move_timer = self.create_timer(0.1, self.move_callback)

        self.get_logger().info(
            f'Waste Spawner started — spawning every {self.spawn_rate}s, '
            f'conveyor speed: {self.conveyor_speed} m/s'
        )

    def spawn_callback(self):
        """Spawn a random waste object at the start of the conveyor."""
        obj_def = random.choice(self.WASTE_OBJECTS)
        self.spawn_count += 1
        instance_name = f"{obj_def['name']}_{self.spawn_count}"

        y_offset = random.uniform(-0.1, 0.1)
        yaw = random.uniform(0, 2 * math.pi)

        sdf_string = self._create_local_sdf(
            instance_name, obj_def['local_model'],
            self.spawn_x, y_offset, self.spawn_z, yaw
        )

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
                with self.lock:
                    self.active_objects.append({
                        'name': instance_name,
                        'x': self.spawn_x,
                        'y': y_offset,
                        'yaw': yaw,
                        'category': obj_def['category'],
                    })
                self.get_logger().info(
                    f'Spawned: {instance_name} ({obj_def["category"]}) '
                    f'at x={self.spawn_x:.2f}, y={y_offset:.2f}'
                )
            else:
                self.get_logger().warn(f'Failed to spawn {instance_name}')
        except Exception as e:
            self.get_logger().error(f'Spawn error: {e}')

    def move_callback(self):
        """Move all active objects along the conveyor (simulate belt motion)."""
        dt = 0.1  # timer period
        remove_list = []

        with self.lock:
            for obj in self.active_objects:
                # Advance position along X axis
                obj['x'] += self.conveyor_speed * dt

                # If object passed the conveyor end, remove it
                if obj['x'] > 1.2:
                    remove_list.append(obj)
                    continue

                # Set new pose in Gazebo
                self._set_pose(obj)

        # Remove objects that fell off the end
        for obj in remove_list:
            self._remove_object(obj['name'])
            with self.lock:
                if obj in self.active_objects:
                    self.active_objects.remove(obj)
            self.get_logger().info(f'Removed: {obj["name"]} (passed conveyor end)')

    def _set_pose(self, obj):
        """Set the pose of an object in Gazebo."""
        try:
            req = (
                f'name: "{obj["name"]}", '
                f'position: {{x: {obj["x"]}, y: {obj["y"]}, z: {self.spawn_z}}}, '
                f'orientation: {{x: 0, y: 0, z: {math.sin(obj["yaw"]/2)}, w: {math.cos(obj["yaw"]/2)}}}'
            )
            cmd = [
                'gz', 'service', '-s',
                f'/world/{self.world_name}/set_pose',
                '--reqtype', 'gz.msgs.Pose',
                '--reptype', 'gz.msgs.Boolean',
                '--timeout', '100',
                '--req', req,
            ]
            subprocess.run(cmd, capture_output=True, text=True, timeout=1)
        except Exception:
            pass  # Don't spam errors for pose updates

    def _remove_object(self, name):
        """Remove an object from Gazebo."""
        try:
            cmd = [
                'gz', 'service', '-s',
                f'/world/{self.world_name}/remove',
                '--reqtype', 'gz.msgs.Entity',
                '--reptype', 'gz.msgs.Boolean',
                '--timeout', '1000',
                '--req', f'name: "{name}" type: MODEL',
            ]
            subprocess.run(cmd, capture_output=True, text=True, timeout=2)
        except Exception:
            pass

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
