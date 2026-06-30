# 🤖 Plastic and Food Waste Segregation Robot

A **ROS2 Lyrical Luth + Gazebo Jetty** simulation of an AI-powered waste sorting conveyor system using **YOLOv11** computer vision with **dual-camera fusion** and **weight-based anomaly detection**.

## 🎯 Overview

This project simulates a conveyor-belt waste sorting robot that:
1. **Detects** waste objects using **two cameras** (top + side) + YOLOv11
2. **Weighs** objects using a simulated load cell sensor
3. **Fuses** multi-camera vision with weight data for robust classification
4. **Sorts** them into the correct bin (Plastic / Food / Reject) using a servo flap

```
Top Camera ─┐
            ├→ AI Fusion → Weight Check → Sorting Decision
Side Camera ┘        ↑
                 Load Cell
```

## ⭐ Novelty Features

### 1. Multi-Camera Waste Inspection ⭐⭐⭐⭐⭐
Two cameras provide complementary views:
- **Top RGB camera** — overhead view for shape/color detection
- **Side RGB camera** — lateral view to catch stacked/hidden objects

Confidence-weighted voting fuses both detections, improving accuracy over single-camera systems.

### 2. Weight + Vision Fusion ⭐⭐⭐⭐☆
Combines computer vision with physical weight sensing:
- YOLO detects "plastic bottle"
- Load cell measures 700g (normal empty bottle: 30–60g)
- System infers: **bottle filled with liquid → reject bin**

```
Plastic Detected
       ↓
  Weight Check
       ↓
  Too Heavy?
       ↓
 Drain/Reject Bin
```

## 📦 Packages

| Package | Description |
|---------|-------------|
| `waste_interfaces` | Custom messages (`WasteDetection`, `FusedDetection`, `WeightMeasurement`, `SortingCommand`) |
| `waste_robot_description` | URDF/Xacro robot model (dual cameras, servo flap, load cell, 3 bins) |
| `waste_robot_gazebo` | Gazebo world, waste object models (Fuel + custom), spawner |
| `waste_detection` | YOLOv11 + mock detection, sensor fusion, load cell simulator |
| `waste_sorting_controller` | Servo flap control with fusion + weight anomaly handling |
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

# 3. Launch with fusion enabled (mock detection)
ros2 launch waste_bringup waste_sorting_full.launch.py gui:=true use_mock:=true

# 4. Launch with real YOLO (requires trained model)
ros2 launch waste_bringup waste_sorting_full.launch.py gui:=true use_mock:=false

# 5. Launch with TensorRT (fastest — requires exported engine)
ros2 launch waste_bringup waste_sorting_full.launch.py gui:=true use_mock:=false use_trt:=true
```

## 🧠 YOLOv11 Training

1. Get dataset from [Roboflow Universe](https://universe.roboflow.com/) — search "waste classification"
2. Prepare & train:
   ```bash
   cd training/
   python3 prepare_dataset.py --local ./dataset
   bash train.sh
   ```
3. Model is auto-copied to `src/waste_detection/model/best.pt`
4. Optional TensorRT export: `bash training/export_tensorrt.sh`

See [training/README.md](training/README.md) for the full guide.

## 📐 Robot Design

```
 ___________________________
|        Top Camera         |
|___________________________|
        │
   ┌─ Side Camera
   │
   Conveyor Belt + Load Cell
========================
          ▼
    Servo Flap
    /    |    \
Plastic  Reject  Food
 Bin     Bin     Bin
```

## 📡 ROS2 Topics

| Topic | Type | Description |
|-------|------|-------------|
| `/camera/image_raw` | `sensor_msgs/Image` | Top camera feed |
| `/side_camera/image_raw` | `sensor_msgs/Image` | Side camera feed |
| `/top_camera/detected_objects` | `WasteDetection` | Top camera detections |
| `/side_camera/detected_objects` | `WasteDetection` | Side camera detections |
| `/load_cell/weight` | `WeightMeasurement` | Weight sensor data |
| `/fused_detection` | `FusedDetection` | Fused multi-sensor decision |
| `/detected_objects` | `WasteDetection` | Legacy single-camera output |
| `/servo_position_controller/commands` | `Float64MultiArray` | Servo commands |

## 📄 License

Apache 2.0
