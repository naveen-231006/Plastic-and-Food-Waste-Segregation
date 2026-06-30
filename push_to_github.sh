#!/bin/zsh
# ============================================================
# Push waste_robot_ws to GitHub
# Run this in your terminal:  zsh push_to_github.sh
# ============================================================
set -e

cd /home/alien/Food/waste_robot_ws

echo "🔧 Setting git identity..."
git config user.name "naveen-231006"
git config user.email "naveen231006@gmail.com"

# Make training scripts executable
chmod +x training/*.sh

echo "📦 Staging all files..."
git add --all

echo "📝 Committing..."
git commit -m "feat: add YOLOv11 training pipeline + TensorRT inference support

Training pipeline (training/):
- prepare_dataset.py: Roboflow dataset download + validation + data.yaml gen
- train.sh: one-command training, auto GPU detection, VRAM-aware batch sizing
- export_tensorrt.sh: export best.pt → TensorRT engine (FP16/INT8/FP32)
- benchmark.sh: PyTorch vs TensorRT speed comparison
- README.md: comprehensive training guide with Google Colab instructions

TensorRT inference:
- trt_detection_node.py: ROS 2 node for TensorRT-optimized YOLO inference
- 3-mode detection: use_mock / YOLO PyTorch / TensorRT engine
- Launch: use_mock:=false use_trt:=true for TensorRT mode

Updated:
- detection.launch.py: tri-state detection via OpaqueFunction
- waste_sorting_full.launch.py: forward use_trt flag
- setup.py: registered trt_detection_node
- WALKTHROUGH.md + README.md: updated training docs
- .gitignore: added training/dataset/ and training/runs/"

echo "🔗 Adding remote..."
git remote add origin https://github.com/naveen-231006/Plastic-and-Food-Waste-Segregation.git 2>/dev/null || echo "Remote already exists"

echo "🚀 Pushing to GitHub..."
git push -u origin main

echo "✅ Successfully pushed to GitHub!"
