#!/usr/bin/env python3
"""
Model optimization script for production deployment
Exports YOLOv8 models to ONNX or TensorRT for faster inference
"""
import argparse
from pathlib import Path
from ultralytics import YOLO

def optimize_model(model_name: str, format: str = 'onnx', half: bool = False):
    """
    Optimize YOLOv8 model for production

    Args:
        model_name: YOLOv8 model name (e.g., 'yolov8n', 'yolov8s')
        format: Export format ('onnx', 'engine' for TensorRT)
        half: Use FP16 precision (faster, less accurate)
    """
    print(f"Loading model: {model_name}")
    model = YOLO(f"{model_name}.pt")

    print(f"Exporting to {format} format...")

    export_args = {
        'format': format,
        'half': half,
        'simplify': True if format == 'onnx' else False,
    }

    # Export model
    model.export(**export_args)

    print(f"Model exported successfully!")
    print(f"Location: {Path.cwd()}/{model_name}.{format}")

    # Run benchmark
    print("\nRunning benchmark...")
    model.benchmark()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Optimize YOLOv8 models')
    parser.add_argument('--model', type=str, default='yolov8n',
                       help='Model name (yolov8n, yolov8s, yolov8m, yolov8l, yolov8x)')
    parser.add_argument('--format', type=str, default='onnx',
                       choices=['onnx', 'engine'],
                       help='Export format (onnx or engine for TensorRT)')
    parser.add_argument('--half', action='store_true',
                       help='Use FP16 precision')

    args = parser.parse_args()

    optimize_model(args.model, args.format, args.half)
