#!/usr/bin/env python3
"""
Waste Dataset Preparation Script

Downloads a waste classification dataset from Roboflow and organizes it
into the YOLO format expected by Ultralytics for training.

Usage:
    python3 prepare_dataset.py --api-key YOUR_ROBOFLOW_API_KEY
    python3 prepare_dataset.py --local /path/to/existing/dataset

The script will:
1. Download the dataset (or use a local copy)
2. Validate the directory structure
3. Remap class names to our waste categories if needed
4. Generate a data.yaml file for training
"""

import argparse
import os
import sys
import shutil
import yaml


# ──────────────────────────────────────────────────────────────
# Waste class definitions — these match yolo_detection_node.py
# ──────────────────────────────────────────────────────────────
WASTE_CLASSES = [
    'plastic_bottle',
    'plastic_bag',
    'cup',
    'can',
    'banana',
    'apple',
    'orange',
    'food_box',
    'food_waste',
    'cardboard',
    'glass',
]

# Map class names to broad sorting categories (for reference)
SORTING_MAP = {
    'plastic_bottle': 'plastic',
    'plastic_bag': 'plastic',
    'cup': 'plastic',
    'can': 'plastic',
    'banana': 'food',
    'apple': 'food',
    'orange': 'food',
    'food_box': 'food',
    'food_waste': 'food',
    'cardboard': 'other',
    'glass': 'other',
}


def download_roboflow_dataset(api_key, workspace, project, version, output_dir):
    """Download dataset from Roboflow using their Python SDK."""
    try:
        from roboflow import Roboflow
    except ImportError:
        print("ERROR: roboflow not installed. Run: pip install roboflow")
        sys.exit(1)

    rf = Roboflow(api_key=api_key)
    proj = rf.workspace(workspace).project(project)
    dataset = proj.version(version).download(
        "yolov11",
        location=output_dir,
    )
    print(f"✅ Dataset downloaded to: {output_dir}")
    return dataset


def validate_yolo_structure(dataset_dir):
    """Validate that the dataset has the expected YOLO structure."""
    required = ['train/images', 'train/labels', 'valid/images', 'valid/labels']
    missing = []

    for subdir in required:
        full_path = os.path.join(dataset_dir, subdir)
        if not os.path.isdir(full_path):
            missing.append(subdir)

    if missing:
        print(f"⚠️  Missing directories: {', '.join(missing)}")
        print(f"   Expected structure in: {dataset_dir}")
        print("   train/images/  train/labels/  valid/images/  valid/labels/")

        # Try alternate names (Roboflow sometimes uses 'val' instead of 'valid')
        alt_valid = os.path.join(dataset_dir, 'val')
        valid_dir = os.path.join(dataset_dir, 'valid')
        if os.path.isdir(alt_valid) and not os.path.isdir(valid_dir):
            print("   Found 'val/' — renaming to 'valid/'")
            shutil.move(alt_valid, valid_dir)
            return validate_yolo_structure(dataset_dir)  # Re-validate

        return False

    # Count files
    train_imgs = len(os.listdir(os.path.join(dataset_dir, 'train/images')))
    train_lbls = len(os.listdir(os.path.join(dataset_dir, 'train/labels')))
    val_imgs = len(os.listdir(os.path.join(dataset_dir, 'valid/images')))
    val_lbls = len(os.listdir(os.path.join(dataset_dir, 'valid/labels')))

    print(f"📊 Dataset statistics:")
    print(f"   Training:   {train_imgs} images, {train_lbls} labels")
    print(f"   Validation: {val_imgs} images, {val_lbls} labels")

    if train_imgs == 0:
        print("❌ No training images found!")
        return False

    return True


def generate_data_yaml(dataset_dir, class_names=None):
    """Generate data.yaml file for YOLO training."""
    if class_names is None:
        # Try to read from existing data.yaml
        existing = os.path.join(dataset_dir, 'data.yaml')
        if os.path.isfile(existing):
            with open(existing, 'r') as f:
                existing_config = yaml.safe_load(f)
                if 'names' in existing_config:
                    class_names = existing_config['names']
                    print(f"📋 Using existing classes from data.yaml: {class_names}")

    if class_names is None:
        class_names = WASTE_CLASSES
        print(f"📋 Using default waste classes: {class_names}")

    data_config = {
        'path': os.path.abspath(dataset_dir),
        'train': 'train/images',
        'val': 'valid/images',
        'nc': len(class_names),
        'names': class_names,
    }

    # Check for test split
    test_dir = os.path.join(dataset_dir, 'test/images')
    if os.path.isdir(test_dir) and len(os.listdir(test_dir)) > 0:
        data_config['test'] = 'test/images'

    output_path = os.path.join(dataset_dir, 'data.yaml')
    with open(output_path, 'w') as f:
        yaml.dump(data_config, f, default_flow_style=False, sort_keys=False)

    print(f"✅ Generated: {output_path}")
    print(f"   Classes ({len(class_names)}): {', '.join(class_names)}")

    return output_path


def main():
    parser = argparse.ArgumentParser(
        description='Prepare waste classification dataset for YOLO training',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Use a local dataset (from Roboflow manual download)
  python3 prepare_dataset.py --local ./my_waste_dataset

  # Download from Roboflow API
  python3 prepare_dataset.py --api-key YOUR_KEY \\
      --workspace your-workspace --project waste-classification --version 1

  # Use default waste classes
  python3 prepare_dataset.py --local ./dataset --use-default-classes
        """,
    )

    parser.add_argument(
        '--local', type=str, default=None,
        help='Path to locally downloaded dataset directory',
    )
    parser.add_argument(
        '--api-key', type=str, default=None,
        help='Roboflow API key (found at app.roboflow.com/settings)',
    )
    parser.add_argument(
        '--workspace', type=str, default='',
        help='Roboflow workspace name',
    )
    parser.add_argument(
        '--project', type=str, default='waste-classification',
        help='Roboflow project name',
    )
    parser.add_argument(
        '--version', type=int, default=1,
        help='Roboflow dataset version',
    )
    parser.add_argument(
        '--output', type=str, default='./dataset',
        help='Output directory for the prepared dataset',
    )
    parser.add_argument(
        '--use-default-classes', action='store_true',
        help='Force use of our 11 default waste classes',
    )

    args = parser.parse_args()

    print("=" * 60)
    print("🗑️  Waste Dataset Preparation Tool")
    print("=" * 60)

    # Determine dataset directory
    if args.local:
        dataset_dir = os.path.abspath(args.local)
        if not os.path.isdir(dataset_dir):
            print(f"❌ Directory not found: {dataset_dir}")
            sys.exit(1)
        print(f"📂 Using local dataset: {dataset_dir}")
    elif args.api_key:
        dataset_dir = os.path.abspath(args.output)
        print(f"⬇️  Downloading from Roboflow...")
        download_roboflow_dataset(
            args.api_key, args.workspace, args.project,
            args.version, dataset_dir,
        )
    else:
        print("❌ Please provide either --local or --api-key")
        print("   Run with --help for usage examples")
        sys.exit(1)

    # Validate structure
    print(f"\n🔍 Validating dataset structure...")
    if not validate_yolo_structure(dataset_dir):
        print("❌ Dataset validation failed. Please check the directory structure.")
        sys.exit(1)

    # Generate data.yaml
    print(f"\n📝 Generating data.yaml...")
    class_names = WASTE_CLASSES if args.use_default_classes else None
    data_yaml_path = generate_data_yaml(dataset_dir, class_names)

    # Summary
    print(f"\n{'=' * 60}")
    print(f"✅ Dataset ready for training!")
    print(f"{'=' * 60}")
    print(f"\nNext steps:")
    print(f"  1. cd {os.path.dirname(os.path.abspath(__file__))}")
    print(f"  2. bash train.sh {data_yaml_path}")
    print(f"\nOr manually:")
    print(f"  yolo task=detect mode=train model=yolo11n.pt \\")
    print(f"       data={data_yaml_path} epochs=100 imgsz=640")


if __name__ == '__main__':
    main()
