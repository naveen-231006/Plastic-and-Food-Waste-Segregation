# 🤖 Plastic and Food Waste Segregation Robot

A **ROS 2 Lyrical Luth + Gazebo Jetty** simulation of an AI-powered waste sorting conveyor system using **YOLOv11** computer vision with **dual-camera fusion** and **weight-based anomaly detection**.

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

### 3. Three Detection Backends
| Mode | Command | Requirements |
|------|---------|--------------|
| **Mock** | `use_mock:=true` | None (uses color thresholding) |
| **YOLO PyTorch** | `use_mock:=false` | Trained `best.pt` model |
| **TensorRT** | `use_mock:=false use_trt:=true` | Exported `best.engine` (2–5× faster) |

## 📦 Packages

| Package | Description |
|---------|-------------|
| `waste_interfaces` | Custom messages (`WasteDetection`, `FusedDetection`, `WeightMeasurement`, `SortingCommand`) |
| `waste_robot_description` | URDF/Xacro robot model (dual cameras, servo flap, load cell, 3 bins) |
| `waste_robot_gazebo` | Gazebo world, waste object models (Fuel + custom), spawner |
| `waste_detection` | YOLOv11 + TensorRT + mock detection, sensor fusion, load cell simulator |
| `waste_sorting_controller` | Servo flap control with fusion + weight anomaly handling |
| `waste_bringup` | Unified launch files |

## 📁 Project Structure

```
waste_robot_ws/
├── src/
│   ├── waste_interfaces/           # Custom ROS 2 messages
│   │   └── msg/
│   │       ├── WasteDetection.msg
│   │       ├── FusedDetection.msg
│   │       ├── WeightMeasurement.msg
│   │       └── SortingCommand.msg
│   │
│   ├── waste_robot_description/    # URDF robot model
│   │   ├── urdf/
│   │   │   ├── waste_robot.urdf.xacro
│   │   │   └── materials.xacro
│   │   ├── config/controllers.yaml
│   │   ├── rviz/config.rviz
│   │   └── launch/display.launch.py
│   │
│   ├── waste_robot_gazebo/         # Gazebo simulation
│   │   ├── worlds/waste_sorting.sdf
│   │   ├── models/                 # Custom SDF models
│   │   │   ├── plastic_bottle/
│   │   │   ├── plastic_cup/
│   │   │   ├── food_box/
│   │   │   ├── paper/
│   │   │   └── unknown_object/
│   │   ├── config/bridge.yaml
│   │   ├── scripts/waste_spawner.py
│   │   └── launch/simulation.launch.py
│   │
│   ├── waste_detection/            # AI detection pipeline
│   │   ├── waste_detection/
│   │   │   ├── yolo_detection_node.py
│   │   │   ├── trt_detection_node.py
│   │   │   ├── mock_detection_node.py
│   │   │   ├── sensor_fusion_node.py
│   │   │   └── load_cell_sim_node.py
│   │   ├── model/                  # Place best.pt / best.engine here
│   │   └── launch/detection.launch.py
│   │
│   ├── waste_sorting_controller/   # Servo control
│   │   ├── waste_sorting_controller/
│   │   │   └── sorting_node.py
│   │   └── launch/sorting.launch.py
│   │
│   └── waste_bringup/              # Unified launch
│       └── launch/
│           ├── waste_sorting_full.launch.py
│           └── rviz.launch.py
│
├── training/                       # YOLOv11 training pipeline
│   ├── prepare_dataset.py
│   ├── train.sh
│   ├── export_tensorrt.sh
│   ├── benchmark.sh
│   └── README.md
│
├── README.md
├── WALKTHROUGH.md
├── LICENSE
├── requirements.txt
└── push_to_github.sh
```

## 🛠️ Requirements

### System
- **Ubuntu 26.04** (or compatible)
- **ROS 2 Lyrical Luth**
- **Gazebo Jetty**
- Python 3.10+

### ROS 2 Packages
```bash
sudo apt install \
  ros-lyrical-ros-gz \
  ros-lyrical-gz-ros2-control \
  ros-lyrical-ros2-control \
  ros-lyrical-ros2-controllers \
  ros-lyrical-robot-state-publisher \
  ros-lyrical-xacro \
  ros-lyrical-cv-bridge \
  ros-lyrical-rviz2 \
  ros-lyrical-joint-state-publisher \
  ros-lyrical-joint-state-publisher-gui
```

### Python (for real YOLO detection)
```bash
pip install -r requirements.txt
```

## 🚀 Quick Start

```bash
# 1. Clone
git clone https://github.com/naveen-231006/Plastic-and-Food-Waste-Segregation.git
cd Plastic-and-Food-Waste-Segregation

# 2. Install ROS 2 dependencies
sudo apt install ros-lyrical-ros-gz ros-lyrical-gz-ros2-control \
  ros-lyrical-ros2-controllers ros-lyrical-xacro ros-lyrical-cv-bridge

# 3. Build
source /opt/ros/lyrical/setup.bash
colcon build --symlink-install
source install/setup.bash

# 4. Launch with fusion enabled (mock detection — no model needed)
ros2 launch waste_bringup waste_sorting_full.launch.py gui:=true use_mock:=true

# 5. Launch with real YOLO (requires trained model)
ros2 launch waste_bringup waste_sorting_full.launch.py gui:=true use_mock:=false

# 6. Launch with TensorRT (fastest — requires exported engine)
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

See [training/README.md](training/README.md) for the full guide including Google Colab instructions.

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

## 📡 ROS 2 Topics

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

## 🏗️ Architecture

```
┌─────────────────────────── Gazebo Jetty ───────────────────────────┐
│   Top Camera ──→ gz topic /camera                                  │
│   Side Camera ──→ gz topic /side_camera                            │
│   Load Cell ──→ gz contact                                         │
│   Waste Objects ──→ Conveyor ──→ Servo Flap ──→ Plastic/Food/Reject│
└────────────────────────────────────────────────────────────────────┘
        │ ros_gz_bridge                    │
        ▼                                  ▼
┌─────── ROS 2 Detection ────────┐  ┌── Sensor Fusion (NOVELTY) ──┐
│  Top Detection Node            │  │  Fusion Node                 │
│  Side Detection Node           │──│  (confidence-weighted vote)  │
│  Load Cell Sim                 │  │  /fused_detection            │
└────────────────────────────────┘  └──────────────────────────────┘
                                              │
                                    ┌─────────▼──────────┐
                                    │  Sorting Node       │
                                    │  → Servo Controller  │
                                    │  → Plastic/Food/     │
                                    │    Reject Bin         │
                                    └─────────────────────┘
```

## 📄 License

Apache 2.0 — see [LICENSE](LICENSE)
