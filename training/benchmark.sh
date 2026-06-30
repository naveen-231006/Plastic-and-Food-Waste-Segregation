#!/bin/bash
# ═══════════════════════════════════════════════════════════════
# Inference Benchmark — Compare PyTorch vs TensorRT Speed
# ═══════════════════════════════════════════════════════════════
# Usage:
#   bash benchmark.sh
#   bash benchmark.sh /path/to/test/image.jpg
# ═══════════════════════════════════════════════════════════════

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_DIR="$(dirname "$SCRIPT_DIR")"
MODEL_DIR="${WORKSPACE_DIR}/src/waste_detection/model"

PT_MODEL="${MODEL_DIR}/best.pt"
ENGINE_MODEL="${MODEL_DIR}/best.engine"

echo "═══════════════════════════════════════════════════════"
echo "📊 Inference Benchmark"
echo "═══════════════════════════════════════════════════════"

python3 -c "
import time
import numpy as np

try:
    from ultralytics import YOLO
except ImportError:
    print('❌ ultralytics not installed')
    exit(1)

# Create dummy image (640x640 RGB)
dummy = np.random.randint(0, 255, (640, 640, 3), dtype=np.uint8)
WARMUP = 5
RUNS = 50

results = {}

# Benchmark PyTorch model
pt_path = '${PT_MODEL}'
import os
if os.path.isfile(pt_path):
    print(f'\n🔵 PyTorch Model: {pt_path}')
    model = YOLO(pt_path)

    # Warmup
    for _ in range(WARMUP):
        model(dummy, verbose=False)

    # Benchmark
    times = []
    for _ in range(RUNS):
        t0 = time.perf_counter()
        model(dummy, verbose=False)
        times.append((time.perf_counter() - t0) * 1000)

    avg = sum(times) / len(times)
    fps = 1000 / avg
    print(f'   Average: {avg:.1f}ms per frame')
    print(f'   FPS:     {fps:.1f}')
    results['PyTorch'] = avg
else:
    print(f'⚠️  PyTorch model not found: {pt_path}')

# Benchmark TensorRT model
engine_path = '${ENGINE_MODEL}'
if os.path.isfile(engine_path):
    print(f'\n🟢 TensorRT Engine: {engine_path}')
    model = YOLO(engine_path)

    # Warmup
    for _ in range(WARMUP):
        model(dummy, verbose=False)

    # Benchmark
    times = []
    for _ in range(RUNS):
        t0 = time.perf_counter()
        model(dummy, verbose=False)
        times.append((time.perf_counter() - t0) * 1000)

    avg = sum(times) / len(times)
    fps = 1000 / avg
    print(f'   Average: {avg:.1f}ms per frame')
    print(f'   FPS:     {fps:.1f}')
    results['TensorRT'] = avg
else:
    print(f'⚠️  TensorRT engine not found: {engine_path}')
    print(f'   Run: bash export_tensorrt.sh')

# Comparison
if len(results) == 2:
    speedup = results['PyTorch'] / results['TensorRT']
    print(f'\n═══════════════════════════════════════════════════════')
    print(f'⚡ TensorRT is {speedup:.1f}× faster than PyTorch')
    print(f'═══════════════════════════════════════════════════════')
elif len(results) == 1:
    print(f'\n⚠️  Only one model available — cannot compare')
else:
    print(f'\n❌ No models found for benchmarking')
"
