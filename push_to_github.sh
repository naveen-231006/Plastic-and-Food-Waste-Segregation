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

echo "📦 Staging all files..."
git add --all

echo "📝 Committing..."
git commit -m "feat: waste sorting robot with dual-camera fusion + weight anomaly detection

Complete ROS2 Lyrical + Gazebo Jetty simulation:
- 6 packages: interfaces, description, gazebo, detection, controller, bringup
- URDF with top + side cameras, load cell, servo flap, 3 bins
- YOLOv11 detection with mock fallback
- NOVELTY: Multi-camera AI fusion (top + side confidence-weighted voting)
- NOVELTY: Weight + vision fusion (load cell anomaly → reject bin)
- Gazebo Fuel models (Apple, Banana, Orange) + custom SDF models
- Comprehensive launch system with configurable parameters"

echo "🔗 Adding remote..."
git remote add origin https://github.com/naveen-231006/Plastic-and-Food-Waste-Segregation.git 2>/dev/null || echo "Remote already exists"

echo "🚀 Pushing to GitHub..."
git push -u origin main

echo "✅ Successfully pushed to GitHub!"
