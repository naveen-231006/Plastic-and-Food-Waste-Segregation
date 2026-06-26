# Waste Sorting Robot — Build Walkthrough

## What Was Built

A complete **ROS2 Lyrical Luth + Gazebo Jetty** waste sorting robot simulation workspace with **47 files** across **6 packages**.

### Architecture

```mermaid
graph LR
    subgraph Gazebo Jetty
        A[Camera Sensor] --> B[gz topic]
        C[Waste Objects] --> D[Conveyor]
        E[Servo Flap] --> F[Plastic Bin]
        E --> G[Food Bin]
    end
    
    subgraph ROS2 Nodes
        B --> H[ros_gz_bridge]
        H --> I["/camera/image_raw"]
        I --> J[waste_detection_node]
        J --> K["/detected_objects"]
        K --> L[sorting_node]
        L --> M["/servo_controller"]
        M --> E
    end
    
    N[waste_spawner] --> C
```

### Packages Created

| # | Package | Type | Files | Purpose |
|---|---------|------|-------|---------|
| 1 | `waste_interfaces` | ament_cmake | 4 | Custom messages (`WasteDetection`, `SortingCommand`) |
| 2 | `waste_robot_description` | ament_cmake | 7 | URDF/Xacro robot model with camera, servo, bins |
| 3 | `waste_robot_gazebo` | ament_cmake | 17 | SDF world, 5 custom models, Fuel refs, spawner, bridge |
| 4 | `waste_detection` | ament_python | 9 | YOLOv11 + mock detection nodes |
| 5 | `waste_sorting_controller` | ament_python | 7 | Servo flap control logic |
| 6 | `waste_bringup` | ament_cmake | 4 | Unified launch orchestration |

---

## How to Build

```bash
# 1. Source ROS2
source /opt/ros/lyrical/setup.bash

# 2. Install dependencies
sudo apt install \
  ros-lyrical-ros-gz \
  ros-lyrical-gz-ros2-control \
  ros-lyrical-ros2-control \
  ros-lyrical-ros2-controllers \
  ros-lyrical-robot-state-publisher \
  ros-lyrical-joint-state-publisher \
  ros-lyrical-joint-state-publisher-gui \
  ros-lyrical-xacro \
  ros-lyrical-cv-bridge \
  ros-lyrical-rviz2

# 3. Build
cd ~/Food/waste_robot_ws
colcon build --symlink-install

# 4. Source workspace
source install/setup.bash
```

## How to Run

### Full Simulation (with mock detection)
```bash
ros2 launch waste_bringup waste_sorting_full.launch.py gui:=true use_mock:=true
```

### Full Simulation (with real YOLO)
```bash
# First place best.pt in waste_detection/model/
ros2 launch waste_bringup waste_sorting_full.launch.py gui:=true use_mock:=false
```

### RViz Only (for monitoring)
```bash
ros2 launch waste_bringup rviz.launch.py
```

### URDF Preview (no Gazebo)
```bash
ros2 launch waste_robot_description display.launch.py
```

## How to Train YOLOv11

1. Go to [universe.roboflow.com](https://universe.roboflow.com/) → search "waste classification"
2. Fork a dataset → export as "YOLOv11 PyTorch"
3. Train:
   ```bash
   pip install ultralytics
   yolo task=detect mode=train model=yolo11n.pt data=data.yaml epochs=100 imgsz=640
   ```
4. Copy `runs/detect/train/weights/best.pt` → `waste_detection/model/best.pt`

## Key Design Decisions

- **Servo flap** instead of robotic arm — simpler physics, more reliable in simulation
- **Gazebo Fuel** for food models (Apple, Banana, Orange) — auto-downloaded, realistic meshes
- **Custom SDF** for plastic items — Fuel doesn't have waste-specific models
- **Mock detection node** — allows full pipeline testing without YOLO training
- **Staggered launch delays** — ensures Gazebo, controllers, and camera are ready before detection starts
- **gz_ros2_control + ForwardCommandController** — simplest position control for a single servo joint
