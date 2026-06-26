# 🤖 Plastic and Food Waste Segregation Robot

A **ROS2 Lyrical Luth + Gazebo Jetty** simulation of an AI-powered waste sorting conveyor system using **YOLOv11** computer vision.

## 🎯 Overview

This project simulates a conveyor-belt waste sorting robot that:
1. **Detects** waste objects using a camera + YOLOv11
2. **Classifies** them as `plastic`, `food`, or `unknown`
3. **Sorts** them into the correct bin using a servo-controlled flap

```
Camera → YOLO Detection → Classification → Servo Flap → Correct Bin
```

## 📦 Packages

| Package | Description |
|---------|-------------|
| `waste_interfaces` | Custom ROS2 messages (`WasteDetection`, `SortingCommand`) |
| `waste_robot_description` | URDF/Xacro robot model (camera, servo flap, bins) |
| `waste_robot_gazebo` | Gazebo world, waste object models, spawner |
| `waste_detection` | YOLOv11 detection + mock fallback node |
| `waste_sorting_controller` | Servo flap control logic |
| `waste_bringup` | Unified launch files |

## 🛠️ Requirements

- **ROS 2 Lyrical Luth** (Ubuntu 26.04)
- **Gazebo Jetty**
- Python 3.x
- OpenCV
- Ultralytics YOLOv11 (for real detection)

## 🚀 Quick Start

```bash
# 1. Install dependencies
sudo apt install ros-lyrical-ros-gz ros-lyrical-gz-ros2-control \
  ros-lyrical-ros2-controllers ros-lyrical-xacro ros-lyrical-cv-bridge

# 2. Build
cd waste_robot_ws
colcon build --symlink-install
source install/setup.bash

# 3. Launch (with mock detection)
ros2 launch waste_bringup waste_sorting_full.launch.py gui:=true use_mock:=true

# 4. Launch (with real YOLO — requires trained model)
ros2 launch waste_bringup waste_sorting_full.launch.py gui:=true use_mock:=false
```

## 🧠 YOLOv11 Training

1. Get dataset from [Roboflow Universe](https://universe.roboflow.com/) — search "waste classification"
2. Train: `yolo task=detect mode=train model=yolo11n.pt data=data.yaml epochs=100 imgsz=640`
3. Place `best.pt` in `src/waste_detection/model/`

See [WALKTHROUGH.md](WALKTHROUGH.md) for full details.

## 📐 Robot Design

```
 ___________________________
|                           |
|        Camera             |
|___________________________|
        │
   Conveyor Belt
========================
          ▼
    Servo Flap
      /   \
Plastic  Food
 Bin      Bin
```

## 📡 ROS2 Topics

| Topic | Type | Direction |
|-------|------|-----------|
| `/camera/image_raw` | `sensor_msgs/Image` | Gazebo → ROS2 |
| `/detected_objects` | `waste_interfaces/WasteDetection` | Detection → Sorting |
| `/servo_position_controller/commands` | `std_msgs/Float64MultiArray` | Sorting → Gazebo |
| `/joint_states` | `sensor_msgs/JointState` | Gazebo → ROS2 |

## 📄 License

Apache 2.0
