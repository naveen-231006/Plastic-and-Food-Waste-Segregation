# 🧠 YOLOv11 Training Guide — Waste Sorting Robot

## Quick Overview

```
┌──────────────┐     ┌──────────┐     ┌──────────────┐     ┌──────────────┐
│  1. Dataset  │ ──▶ │ 2. Train │ ──▶ │  3. Export   │ ──▶ │  4. Deploy   │
│  (Roboflow)  │     │ (YOLOv11)│     │ (TensorRT)  │     │  (ROS 2)     │
└──────────────┘     └──────────┘     └──────────────┘     └──────────────┘
```

## Prerequisites

```bash
# Install on your friend's RTX 3050 machine
pip install ultralytics roboflow pyyaml
```

---

## Step 1: Get the Dataset

### Option A: Roboflow (Recommended)

1. Go to [universe.roboflow.com](https://universe.roboflow.com/)
2. Search **"waste classification"** or **"garbage detection"**
3. Good datasets to look for:
   - **"Waste Classification"** — general waste types
   - **"Garbage Detection"** — real-world trash images
   - **"Recyclable Waste"** — focused on recyclables
4. Click **"Fork"** → your workspace
5. **Export** → Format: **YOLOv11 PyTorch** → Download zip
6. Extract to `training/dataset/`

### Option B: Manual Collection + CVAT Labeling

1. Collect ~200+ images per class (phone camera works)
2. Label with [CVAT](https://www.cvat.ai/) or [Label Studio](https://labelstud.io/)
3. Export as YOLO format

### Prepare the Dataset

```bash
cd ~/Food/waste_robot_ws/training

# If you downloaded a Roboflow zip, extract it first
unzip waste-classification-*.zip -d dataset/

# Validate and generate data.yaml
python3 prepare_dataset.py --local ./dataset
```

---

## Step 2: Train the Model

### One-Command Training

```bash
cd ~/Food/waste_robot_ws/training

# Default: 100 epochs, auto GPU detection
bash train.sh

# Custom data path
bash train.sh ./dataset/data.yaml

# Custom epochs (more = better accuracy, more time)
bash train.sh ./dataset/data.yaml 200
```

### What Happens

| Phase | Details |
|-------|---------|
| **Model** | `yolo11n.pt` (nano — fits your RTX 3050 6GB) |
| **Batch size** | Auto-adjusted for 6GB VRAM (usually 8–16) |
| **Optimizer** | AdamW with lr=0.001 |
| **Early stopping** | After 20 epochs without improvement |
| **Output** | `runs/waste_detect/train/weights/best.pt` |
| **Auto-copy** | `best.pt` is copied to `src/waste_detection/model/` |

### Training Time Estimates (RTX 3050)

| Dataset Size | Epochs | Estimated Time |
|-------------|--------|----------------|
| 500 images | 100 | ~15 minutes |
| 2000 images | 100 | ~45 minutes |
| 5000 images | 100 | ~2 hours |
| 5000 images | 200 | ~4 hours |

### Google Colab Alternative (Free GPU)

If you can't access the RTX 3050 right away:

1. Go to [colab.research.google.com](https://colab.research.google.com)
2. Runtime → Change runtime type → **T4 GPU**
3. Run:
   ```python
   !pip install ultralytics
   from ultralytics import YOLO
   model = YOLO('yolo11n.pt')
   results = model.train(data='/content/dataset/data.yaml', epochs=100, imgsz=640)
   ```
4. Download `best.pt` → place in `src/waste_detection/model/`

---

## Step 3: Export to TensorRT (Optional — For Speed)

This converts the PyTorch model to an optimized TensorRT engine for 2–5× faster inference.

```bash
cd ~/Food/waste_robot_ws/training

# FP16 precision (recommended — best speed/accuracy balance)
bash export_tensorrt.sh

# Or specify precision
bash export_tensorrt.sh ../src/waste_detection/model/best.pt fp16
bash export_tensorrt.sh ../src/waste_detection/model/best.pt int8    # fastest
bash export_tensorrt.sh ../src/waste_detection/model/best.pt fp32    # most accurate
```

### Compare Speed

```bash
bash benchmark.sh
```

Expected output on RTX 3050:
```
🔵 PyTorch Model: best.pt
   Average: 12.3ms per frame
   FPS:     81.3

🟢 TensorRT Engine: best.engine
   Average: 3.8ms per frame
   FPS:     263.2

⚡ TensorRT is 3.2× faster than PyTorch
```

---

## Step 4: Deploy in ROS 2

### With PyTorch Model (default)

```bash
cd ~/Food/waste_robot_ws
colcon build --symlink-install
source install/setup.bash

# Run with trained YOLO model
ros2 launch waste_bringup waste_sorting_full.launch.py gui:=true use_mock:=false
```

### With TensorRT Engine (faster)

```bash
ros2 launch waste_bringup waste_sorting_full.launch.py \
    gui:=true use_mock:=false use_trt:=true
```

---

## Waste Classes

Your model should detect these classes (matching the sorting robot's categories):

| Class | Sorting Bin | Weight Range (g) |
|-------|------------|-------------------|
| `plastic_bottle` | 🔵 Plastic | 30–60 |
| `plastic_bag` | 🔵 Plastic | 5–15 |
| `cup` | 🔵 Plastic | 10–30 |
| `can` | 🔵 Plastic | 15–40 |
| `banana` | 🟢 Food | 100–200 |
| `apple` | 🟢 Food | 150–250 |
| `orange` | 🟢 Food | 150–300 |
| `food_box` | 🟢 Food | 50–200 |
| `food_waste` | 🟢 Food | 20–500 |
| `cardboard` | 🟤 Other | 20–100 |
| `glass` | 🟤 Other | 200–500 |

> **Note:** If your Roboflow dataset uses different class names, the
> `yolo_detection_node.py` has a `LABEL_MAP` that maps common names
> (bottle, banana, etc.) to the correct waste categories automatically.

---

## Directory Structure

```
training/
├── prepare_dataset.py     # Dataset download + validation tool
├── train.sh               # One-command training script
├── export_tensorrt.sh     # TensorRT export script
├── benchmark.sh           # Speed comparison tool
├── README.md              # This file
├── dataset/               # Your downloaded dataset (git-ignored)
│   ├── train/images/
│   ├── train/labels/
│   ├── valid/images/
│   ├── valid/labels/
│   └── data.yaml
└── runs/                  # Training output (git-ignored)
    └── waste_detect/
        └── train/
            └── weights/
                └── best.pt
```

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| **CUDA out of memory** | Reduce batch size: edit `BATCH_SIZE=4` in `train.sh` |
| **Low accuracy (mAP < 0.5)** | Need more training images or more epochs |
| **Model doesn't detect custom classes** | Check class names match between `data.yaml` and `LABEL_MAP` |
| **TensorRT export fails** | Ensure `tensorrt` is installed: `pip install tensorrt` |
| **Slow training on CPU** | Use Google Colab with free T4 GPU |
