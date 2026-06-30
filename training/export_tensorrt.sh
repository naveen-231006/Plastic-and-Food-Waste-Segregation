#!/bin/bash
# ═══════════════════════════════════════════════════════════════
# TensorRT Export Script
# ═══════════════════════════════════════════════════════════════
# Converts trained YOLOv11 best.pt to TensorRT engine for
# faster inference (2–5× speedup on NVIDIA GPUs).
#
# Usage:
#   bash export_tensorrt.sh                    # Use default best.pt
#   bash export_tensorrt.sh /path/to/best.pt   # Custom model path
#   bash export_tensorrt.sh best.pt fp16       # FP16 precision
#   bash export_tensorrt.sh best.pt int8       # INT8 precision (needs calibration data)
#
# Requirements:
#   - NVIDIA GPU with TensorRT support
#   - pip install ultralytics
#   - tensorrt (auto-installed with ultralytics on supported systems)
# ═══════════════════════════════════════════════════════════════

set -e

# ── Configuration ────────────────────────────────────────────
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_DIR="$(dirname "$SCRIPT_DIR")"
MODEL_DIR="${WORKSPACE_DIR}/src/waste_detection/model"

# Input model
MODEL_PATH="${1:-${MODEL_DIR}/best.pt}"
PRECISION="${2:-fp16}"    # fp32, fp16, or int8
IMG_SIZE=640

echo "═══════════════════════════════════════════════════════"
echo "🚀 YOLOv11 → TensorRT Export"
echo "═══════════════════════════════════════════════════════"

# ── Pre-flight checks ───────────────────────────────────────
if [ ! -f "$MODEL_PATH" ]; then
    echo "❌ Model not found: ${MODEL_PATH}"
    echo ""
    echo "Please train a model first:"
    echo "  bash train.sh"
    exit 1
fi

# Check GPU
if ! python3 -c "import torch; assert torch.cuda.is_available()" 2>/dev/null; then
    echo "❌ No NVIDIA GPU detected. TensorRT export requires a GPU."
    exit 1
fi

GPU_NAME=$(python3 -c "import torch; print(torch.cuda.get_device_name(0))")
echo "✅ GPU: ${GPU_NAME}"
echo "📋 Configuration:"
echo "   Input:      ${MODEL_PATH}"
echo "   Precision:  ${PRECISION}"
echo "   Image size: ${IMG_SIZE}"
echo ""

# ── Build export command ─────────────────────────────────────
EXTRA_ARGS=""
case "${PRECISION}" in
    fp16)
        EXTRA_ARGS="half=true"
        echo "⚡ Using FP16 — best balance of speed and accuracy"
        ;;
    int8)
        EXTRA_ARGS="int8=true"
        echo "⚡ Using INT8 — fastest, may have slight accuracy loss"
        ;;
    fp32)
        echo "📐 Using FP32 — full precision (slowest)"
        ;;
    *)
        echo "❌ Unknown precision: ${PRECISION} (use fp32, fp16, or int8)"
        exit 1
        ;;
esac

# ── Export ────────────────────────────────────────────────────
echo ""
echo "🔧 Exporting to TensorRT engine..."
echo ""

yolo export \
    model="${MODEL_PATH}" \
    format=engine \
    imgsz=${IMG_SIZE} \
    device=0 \
    ${EXTRA_ARGS}

# ── Post-export ──────────────────────────────────────────────
# The engine file is generated next to the source .pt file
ENGINE_PATH="${MODEL_PATH%.pt}.engine"

if [ -f "$ENGINE_PATH" ]; then
    ENGINE_SIZE=$(du -h "$ENGINE_PATH" | cut -f1)

    echo ""
    echo "═══════════════════════════════════════════════════════"
    echo "✅ TensorRT export complete!"
    echo "═══════════════════════════════════════════════════════"
    echo ""
    echo "📦 Engine file: ${ENGINE_PATH} (${ENGINE_SIZE})"
    echo ""

    # Copy to model directory if not already there
    TARGET_ENGINE="${MODEL_DIR}/best.engine"
    if [ "$ENGINE_PATH" != "$TARGET_ENGINE" ]; then
        cp "$ENGINE_PATH" "$TARGET_ENGINE"
        echo "📦 Copied → ${TARGET_ENGINE}"
    fi

    echo ""
    echo "🎯 Next steps:"
    echo "   Run with TensorRT in ROS 2:"
    echo "   ros2 launch waste_bringup waste_sorting_full.launch.py \\"
    echo "       use_mock:=false use_trt:=true"
    echo ""
    echo "   Or run inference benchmark:"
    echo "   bash benchmark.sh"
else
    echo "❌ Export failed — engine file not found"
    exit 1
fi
