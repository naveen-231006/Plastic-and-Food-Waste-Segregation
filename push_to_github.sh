#!/bin/zsh
# ============================================================
# Push waste_robot_ws to GitHub
# Run this in your terminal:  zsh push_to_github.sh
# ============================================================
set -e

cd /home/alien/Food/waste_robot_ws

echo "📦 Staging all files..."
git add --all

echo "📝 Committing..."
git commit -m "feat: complete waste sorting robot ROS2 simulation workspace

- 6 ROS2 packages: waste_interfaces, waste_robot_description, 
  waste_robot_gazebo, waste_detection, waste_sorting_controller, waste_bringup
- URDF/Xacro robot model with camera, servo flap, and sorting bins
- Gazebo Jetty world with custom + Fuel waste object models
- YOLOv11 detection node with mock fallback
- Servo flap sorting controller
- Unified bringup launch file
- Targets ROS2 Lyrical Luth + Gazebo Jetty"

echo "🔗 Adding remote..."
git remote add origin https://github.com/naveen-231006/Plastic-and-Food-Waste-Segregation.git 2>/dev/null || echo "Remote already exists"

echo "🚀 Pushing to GitHub..."
git push -u origin main

echo "✅ Successfully pushed to GitHub!"
