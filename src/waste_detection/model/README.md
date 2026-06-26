# YOLOv11 Waste Detection Model

## Where to Get the Dataset

| Source | URL | Notes |
|--------|-----|-------|
| **Roboflow Universe** (recommended) | [universe.roboflow.com](https://universe.roboflow.com/) | Search "waste classification" or "garbage sorting" |
| **Kaggle** | [kaggle.com/datasets](https://www.kaggle.com/datasets) | Search "waste classification dataset" |
| **TACO** | [tacodataset.org](http://tacodataset.org/) | High-quality trash in the wild images |

## How to Train

```bash
# 1. Install ultralytics
pip install ultralytics

# 2. Download dataset from Roboflow (use their export snippet with your API key)
# Export format: "YOLOv11 PyTorch"

# 3. Train
yolo task=detect mode=train model=yolo11n.pt data=data.yaml epochs=100 imgsz=640

# 4. Copy trained model here
cp runs/detect/train/weights/best.pt /path/to/waste_detection/model/best.pt
```

## Google Colab (Free GPU)

1. Create notebook at colab.research.google.com
2. Runtime → Change runtime type → T4 GPU
3. Run the commands above
4. Download `best.pt`

## Place Your Model

Put your trained `best.pt` file in this directory:

```
waste_detection/
  model/
    best.pt    ← your trained model goes here
    README.md  ← this file
```

Then launch with: `ros2 launch waste_detection detection.launch.py use_mock:=false`
