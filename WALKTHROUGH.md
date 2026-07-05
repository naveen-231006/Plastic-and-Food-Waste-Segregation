# Waste Sorting Robot — Build Walkthrough

## What Was Built

A complete **ROS2 Lyrical Luth + Gazebo Jetty** waste sorting robot simulation with **dual-camera AI fusion** and **weight-based anomaly detection**.

### Architecture

```mermaid
graph LR
    subgraph Gazebo Jetty
        A[Top Camera] --> B1[gz topic /camera]
        A2[Side Camera] --> B2[gz topic /side_camera]
        LC[Load Cell] --> B3[gz contact]
        C[Waste Objects] --> D[Conveyor]
        E[Servo Flap] --> F[Plastic Bin]
        E --> G[Food Bin]
        E --> R[Reject Bin]
    end
    
    subgraph ROS2 Detection
        B1 --> H1[Top Detection Node]
        B2 --> H2[Side Detection Node]
        B3 --> H3[Load Cell Sim]
    end
    
    subgraph Sensor Fusion - NOVELTY
        H1 --> FN[Fusion Node]
        H2 --> FN
        H3 --> FN
        FN --> K["/fused_detection"]
    end
    
    K --> L[Sorting Node]
    L --> M[Servo Controller]
    M --> E
    
    N[Waste Spawner] --> C
```

### Packages

| # | Package | Files | Purpose |
|---|---------|-------|---------| 
| 1 | `waste_interfaces` | 6 | Messages: `WasteDetection`, `SortingCommand`, `WeightMeasurement`, `FusedDetection` |
| 2 | `waste_robot_description` | 7 | URDF with dual cameras, load cell, servo, 3 bins |
| 3 | `waste_robot_gazebo` | 17 | SDF world, Fuel models, spawner, bridge |
| 4 | `waste_detection` | 12 | YOLO + TensorRT + mock + sensor fusion + load cell sim |
| 5 | `waste_sorting_controller` | 7 | Servo control with fusion + reject support |
| 6 | `waste_bringup` | 4 | Unified launch |

---

## Novelty Features

### Multi-Camera Fusion
- **Top camera**: Overhead RGB view — best for flat objects, shape detection
- **Side camera**: Lateral RGB view — catches stacked/occluded objects
- **Fusion**: Confidence-weighted voting (top=60%, side=40%) with agreement bonus
- When cameras disagree, the higher-scoring one wins with a confidence penalty

### Weight + Vision Fusion
- Load cell measures object weight on the conveyor
- Known weight profiles per waste type (e.g., empty plastic bottle: 30-60g)
- If measured weight exceeds 3× the expected max → **weight anomaly**
- Anomalous objects go to **reject bin** instead of recycling
- Example: YOLO says "plastic bottle" (30g expected), load cell reads 700g → filled with liquid → reject

### Three Detection Backends
| Mode | Launch Flags | Model Required |
|------|-------------|----------------|
| Mock detection | `use_mock:=true` | None |
| YOLO PyTorch | `use_mock:=false` | `best.pt` |
| TensorRT engine | `use_mock:=false use_trt:=true` | `best.engine` |

---

## How to Build

```bash
source /opt/ros/lyrical/setup.bash

sudo apt install \
  ros-lyrical-ros-gz ros-lyrical-gz-ros2-control \
  ros-lyrical-ros2-control ros-lyrical-ros2-controllers \
  ros-lyrical-robot-state-publisher ros-lyrical-xacro \
  ros-lyrical-cv-bridge ros-lyrical-rviz2 \
  ros-lyrical-joint-state-publisher ros-lyrical-joint-state-publisher-gui

cd ~/Food/waste_robot_ws
colcon build --symlink-install
source install/setup.bash
```

## How to Run

```bash
# Full simulation with fusion (mock detection — no model needed)
ros2 launch waste_bringup waste_sorting_full.launch.py gui:=true use_mock:=true

# Full simulation with real YOLO (PyTorch — requires best.pt)
ros2 launch waste_bringup waste_sorting_full.launch.py gui:=true use_mock:=false

# Full simulation with TensorRT (fastest — requires best.engine)
ros2 launch waste_bringup waste_sorting_full.launch.py gui:=true use_mock:=false use_trt:=true

# RViz monitoring (shows both cameras + robot model)
ros2 launch waste_bringup rviz.launch.py

# URDF preview only
ros2 launch waste_robot_description display.launch.py
```

## How to Train YOLOv11

### Quick Method

1. Go to [universe.roboflow.com](https://universe.roboflow.com/) → search "waste classification"
2. Fork dataset → export as "YOLOv11 PyTorch" → extract to `training/dataset/`
3. Prepare and train:
   ```bash
   cd training/
   python3 prepare_dataset.py --local ./dataset
   bash train.sh
   ```
4. Model is auto-copied to `waste_detection/model/best.pt`

### TensorRT Export (Optional — 2–5× speedup)

```bash
bash training/export_tensorrt.sh
bash training/benchmark.sh   # Compare PyTorch vs TensorRT speed
```

See [training/README.md](training/README.md) for the full guide including Google Colab instructions.

## Key Design Decisions

- **Dual cameras** for robustness against occlusion and stacking
- **Weight sensor** to catch contaminated recyclables (filled bottles, etc.)
- **Reject bin** as third output for anomalous objects
- **Servo flap** instead of robotic arm — simpler physics
- **Gazebo Fuel** models for realistic food items (Apple, Banana, Orange)
- **Mock detection** allows full pipeline testing without YOLO
- **TensorRT support** for deployment on resource-constrained hardware
- **Staggered launch delays** ensure proper startup ordering
- **OpaqueFunction** for clean tri-state detection mode selection in launch
