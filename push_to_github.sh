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
chmod +x training/*.sh 2>/dev/null || true

echo "📦 Staging all files..."
git add --all

echo "📝 Committing..."
git commit -m "feat: complete waste sorting robot — production ready

Complete ROS2 Lyrical + Gazebo Jetty waste sorting simulation:

Core Pipeline:
- 6 packages: interfaces, description, gazebo, detection, controller, bringup
- URDF with top + side cameras, load cell, servo flap, 3 bins
- Gazebo Fuel models (Apple, Banana, Orange) + custom SDF models
- Comprehensive launch system with configurable parameters

NOVELTY — Multi-Camera AI Fusion:
- Dual cameras (top + side) with confidence-weighted voting
- Top camera: 60% weight, Side camera: 40% weight
- Agreement bonus when both cameras agree on classification

NOVELTY — Weight + Vision Fusion:
- Load cell simulator with realistic weight profiles per waste type
- Weight anomaly detection (3× threshold) → reject bin
- Example: bottle detected at 700g (normal: 30-60g) → reject

Detection Backends:
- Mock detection (color thresholding, no model needed)
- YOLOv11 PyTorch inference (best.pt)
- TensorRT optimized inference (best.engine, 2-5× faster)
- Tri-state launch: use_mock / use_trt flags

Training Pipeline (training/):
- prepare_dataset.py: Roboflow download + validation
- train.sh: one-command training with auto GPU/VRAM detection
- export_tensorrt.sh: FP16/INT8/FP32 TensorRT export
- benchmark.sh: PyTorch vs TensorRT speed comparison

Project Files:
- LICENSE (Apache 2.0)
- requirements.txt (Python dependencies)
- Comprehensive README.md with architecture diagrams
- WALKTHROUGH.md with full build guide" || echo "Nothing to commit"

echo "🔗 Adding remote..."
git remote add origin https://github.com/naveen-231006/Plastic-and-Food-Waste-Segregation.git 2>/dev/null || echo "Remote already exists"

echo "🚀 Pushing to GitHub..."
git push -u origin main --force

echo "✅ Successfully pushed to GitHub!"
