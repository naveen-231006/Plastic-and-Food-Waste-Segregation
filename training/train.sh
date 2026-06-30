#!/bin/bash
# ═══════════════════════════════════════════════════════════════
# Waste Detection Model Training Script
# ═══════════════════════════════════════════════════════════════
# Usage:
#   bash train.sh                          # Use default data.yaml path
#   bash train.sh /path/to/data.yaml       # Custom dataset config
#   bash train.sh /path/to/data.yaml 200   # Custom epochs
#
# Requirements:
#   - NVIDIA GPU (RTX 3050 6GB is sufficient)
#   - pip install ultralytics
# ═══════════════════════════════════════════════════════════════

set -e

# ── Configuration ────────────────────────────────────────────
DATA_YAML="${1:-./dataset/data.yaml}"
EPOCHS="${2:-100}"
MODEL="yolo11n.pt"            # nano model — fits in 6GB VRAM
IMG_SIZE=640
BATCH_SIZE=16                  # Reduce to 8 if you get OOM errors
DEVICE=0                       # GPU index (0 = first GPU)
PROJECT="runs/waste_detect"
NAME="train"

# Output directories
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_DIR="$(dirname "$SCRIPT_DIR")"
MODEL_DIR="${WORKSPACE_DIR}/src/waste_detection/model"

# ── Pre-flight checks ───────────────────────────────────────
echo "═══════════════════════════════════════════════════════"
echo "🗑️  Waste Detection — YOLOv11 Training"
echo "═══════════════════════════════════════════════════════"

# Check ultralytics
if ! python3 -c "import ultralytics" 2>/dev/null; then
    echo "⚠️  ultralytics not found. Installing..."
    pip install ultralytics
fi

# Check data.yaml exists
if [ ! -f "$DATA_YAML" ]; then
    echo "❌ data.yaml not found at: $DATA_YAML"
    echo ""
    echo "Please prepare your dataset first:"
    echo "  python3 prepare_dataset.py --local /path/to/dataset"
    echo ""
    echo "Or download from Roboflow:"
    echo "  python3 prepare_dataset.py --api-key YOUR_KEY"
    exit 1
fi

# Check GPU
if python3 -c "import torch; assert torch.cuda.is_available()" 2>/dev/null; then
    GPU_NAME=$(python3 -c "import torch; print(torch.cuda.get_device_name(0))")
    GPU_MEM=$(python3 -c "import torch; print(f'{torch.cuda.get_device_properties(0).total_mem / 1024**3:.1f}GB')")
    echo "✅ GPU: ${GPU_NAME} (${GPU_MEM})"

    # Auto-adjust batch size for small VRAM
    if python3 -c "import torch; exit(0 if torch.cuda.get_device_properties(0).total_mem < 7 * 1024**3 else 1)" 2>/dev/null; then
        BATCH_SIZE=8
        echo "⚠️  Small VRAM detected — using batch_size=${BATCH_SIZE}"
    fi
else
    echo "⚠️  No CUDA GPU detected — training on CPU (SLOW)"
    DEVICE="cpu"
fi

echo "📋 Configuration:"
echo "   Model:      ${MODEL}"
echo "   Dataset:    ${DATA_YAML}"
echo "   Epochs:     ${EPOCHS}"
echo "   Image size: ${IMG_SIZE}"
echo "   Batch size: ${BATCH_SIZE}"
echo "   Device:     ${DEVICE}"
echo "   Output:     ${PROJECT}/${NAME}"
echo ""

# ── Train ────────────────────────────────────────────────────
echo "🚀 Starting training..."
echo ""

yolo task=detect mode=train \
    model=${MODEL} \
    data=${DATA_YAML} \
    epochs=${EPOCHS} \
    imgsz=${IMG_SIZE} \
    batch=${BATCH_SIZE} \
    device=${DEVICE} \
    project=${PROJECT} \
    name=${NAME} \
    exist_ok=true \
    pretrained=true \
    optimizer=AdamW \
    lr0=0.001 \
    patience=20 \
    save=true \
    plots=true

# ── Post-training ────────────────────────────────────────────
BEST_PT="${PROJECT}/${NAME}/weights/best.pt"

if [ -f "$BEST_PT" ]; then
    echo ""
    echo "═══════════════════════════════════════════════════════"
    echo "✅ Training complete!"
    echo "═══════════════════════════════════════════════════════"
    echo ""
    echo "📊 Results:"
    echo "   Best weights: ${BEST_PT}"
    echo "   Plots:        ${PROJECT}/${NAME}/"
    echo ""

    # Copy to model directory
    mkdir -p "${MODEL_DIR}"
    cp "${BEST_PT}" "${MODEL_DIR}/best.pt"
    echo "📦 Copied best.pt → ${MODEL_DIR}/best.pt"
    echo ""
    echo "🎯 Next steps:"
    echo "   1. Export to TensorRT (optional, for speed):"
    echo "      bash export_tensorrt.sh"
    echo ""
    echo "   2. Test in ROS 2:"
    echo "      ros2 launch waste_bringup waste_sorting_full.launch.py use_mock:=false"
else
    echo "❌ Training failed — best.pt not found"
    exit 1
fi
