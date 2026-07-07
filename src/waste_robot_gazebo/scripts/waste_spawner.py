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
from std_msgs.msg import Float64MultiArray, String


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
        # Track active objects: {'name': str, 'x': float, 'y': float, 'yaw': float, 'target_y': float, 'physics_active': bool}
        self.active_objects = []
        self.lock = threading.Lock()
        self.last_move_time = self.get_clock().now()

        # Subscribe to sorting decisions (published only when a classification decision is made)
        self.decision_sub = self.create_subscription(
            String,
            '/sorting_decision',
            self.decision_callback,
            10
        )

        # Timer: spawn new objects
        self.spawn_timer = self.create_timer(self.spawn_rate, self.spawn_callback)

        # Timer: move objects along conveyor (5 Hz for smooth motion)
        self.move_timer = self.create_timer(0.2, self.move_callback)

        self.get_logger().info(
            f'Waste Spawner started — spawning every {self.spawn_rate}s, '
            f'conveyor speed: {self.conveyor_speed} m/s'
        )

    def decision_callback(self, msg):
        """Callback for sorting decision."""
        decision = msg.data
        
        # Assign target_y to the closest eligible object based on the explicit decision
        with self.lock:
            target_obj = None
            max_x = -999.0
            for obj in self.active_objects:
                # Find the object closest to the paddle (highest X but has not reached the paddle at x=0.95)
                # and must be past the early zone (x >= 0.0) to prevent misassociating with newly spawned objects.
                if 0.0 <= obj['x'] < 0.95 and obj.get('target_y') is None:
                    if obj['x'] > max_x:
                        max_x = obj['x']
                        target_obj = obj
            
            if target_obj is not None:
                if 'food' in decision:
                    target_obj['target_y'] = 0.33  # Food bin (positive Y)
                elif 'plastic' in decision:
                    target_obj['target_y'] = -0.33  # Plastic bin (negative Y)
                else:
                    target_obj['target_y'] = 0.0  # Reject / Unknown bin (neutral)
                self.get_logger().info(
                    f"Assigned target_y={target_obj['target_y']} to {target_obj['name']} "
                    f"at x={target_obj['x']:.2f} based on sorting decision: {decision}"
                )

    def spawn_callback(self):
        """Spawn a random waste object at the start of the conveyor."""
        # Limit active objects to 30 so they accumulate nicely in the bins
        with self.lock:
            if len(self.active_objects) >= 30:
                # Remove the oldest object first
                oldest = self.active_objects.pop(0)
                self._remove_object(oldest['name'])
                self.get_logger().info(f'Removed oldest: {oldest["name"]}')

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
                        'target_y': None,
                        'physics_active': False,
                    })
                self.get_logger().info(
                    f'Spawned: {instance_name} ({obj_def["category"]}) '
                    f'at x={self.spawn_x:.2f}, y={y_offset:.2f}'
                )
            else:
                self.get_logger().warning(f'Failed to spawn {instance_name}')
        except Exception as e:
            self.get_logger().error(f'Spawn error: {e}')



    def move_callback(self):
        """Move all active objects along the conveyor with curved trajectory guiding."""
        now = self.get_clock().now()
        dt = (now - self.last_move_time).nanoseconds / 1e9
        self.last_move_time = now

        # Bound dt to prevent huge jumps during initialization or lag
        dt = max(0.01, min(0.5, dt))

        with self.lock:
            for obj in self.active_objects:
                # If Gazebo physics has already taken over for this object, do not override its pose.
                if obj.get('physics_active', False):
                    continue

                # Advance position along X axis
                obj['x'] += self.conveyor_speed * dt

                # If the object has passed the paddle zone without getting a deflection command, lock it to reject bin (0.0)
                if obj['x'] > 0.80 and obj.get('target_y') is None:
                    obj['target_y'] = 0.0

                target_y = obj.get('target_y')

                # Before sorting point (x < 0.80), keep on belt and LERP to center
                if obj['x'] < 0.80:
                    obj['y'] += (0.0 - obj['y']) * min(1.0, 5.0 * dt)
                # After sorting point, curve into the respective bin
                elif target_y is not None:
                    if target_y in [0.33, -0.33]:
                        # Progression along the curve from x=0.80 to x=1.15
                        t = (obj['x'] - 0.80) / (1.15 - 0.80)
                        t = max(0.0, min(1.0, t))
                        # Use sine wave for a smooth curved trajectory
                        obj['y'] = target_y * math.sin(t * math.pi / 2)
                        
                        # Calculate tangent angle for realistic object rotation (yaw) along the curve
                        dy_dx = (target_y / 0.35) * (math.pi / 2) * math.cos(t * math.pi / 2)
                        target_yaw = math.atan2(dy_dx, 1.0)
                        obj['yaw'] += (target_yaw - obj['yaw']) * min(1.0, 10.0 * dt)
                    else:
                        # Reject bin (straight path)
                        obj['y'] += (0.0 - obj['y']) * min(1.0, 8.0 * dt)

                # Hand over to physics when object is positioned over its respective bin:
                # Food/Plastic bins center is at x=1.20, so hand over at x >= 1.12
                # Reject bin center is at x=1.50, so hand over at x >= 1.40
                if target_y in [0.33, -0.33]:
                    if obj['x'] >= 1.12:
                        obj['physics_active'] = True
                        self.get_logger().info(f'Handed over: {obj["name"]} to Gazebo physics (guided to y={target_y:.2f})')
                        continue
                else:
                    if obj['x'] >= 1.40:
                        obj['physics_active'] = True
                        self.get_logger().info(f'Handed over: {obj["name"]} to Gazebo physics (reject bin)')
                        continue

                # Adjust Z according to the 5-degree slope starting at x=0.90
                z_val = self.spawn_z
                if obj['x'] > 0.90:
                    z_val -= (obj['x'] - 0.90) * math.sin(0.09)

                # Set new pose in Gazebo (only while on conveyor/ramp)
                self._set_pose(obj, z_val)

    def _set_pose(self, obj, z_val):
        """Set the pose of an object in Gazebo asynchronously using Popen to prevent blocking."""
        try:
            pitch = 0.09 if obj['x'] > 0.90 else 0.0
            cp = math.cos(pitch / 2)
            sp = math.sin(pitch / 2)
            cy = math.cos(obj['yaw'] / 2)
            sy = math.sin(obj['yaw'] / 2)

            qx = -sp * sy
            qy = sp * cy
            qz = cp * sy
            qw = cp * cy

            req = (
                f'name: "{obj["name"]}", '
                f'position: {{x: {obj["x"]}, y: {obj["y"]}, z: {z_val}}}, '
                f'orientation: {{x: {qx}, y: {qy}, z: {qz}, w: {qw}}}'
            )
            cmd = [
                'gz', 'service', '-s',
                f'/world/{self.world_name}/set_pose',
                '--reqtype', 'gz.msgs.Pose',
                '--reptype', 'gz.msgs.Boolean',
                '--timeout', '1000',
                '--req', req,
            ]
            # Use Popen to run asynchronously so we don't wait for execution
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as e:
            self.get_logger().error(f'set_pose exception: {e}')

    def _remove_object(self, name):
        """Remove an object from Gazebo asynchronously using Popen to prevent blocking."""
        try:
            cmd = [
                'gz', 'service', '-s',
                f'/world/{self.world_name}/remove',
                '--reqtype', 'gz.msgs.Entity',
                '--reptype', 'gz.msgs.Boolean',
                '--timeout', '1000',
                '--req', f'name: "{name}" type: MODEL',
            ]
            # Use Popen to run asynchronously
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
