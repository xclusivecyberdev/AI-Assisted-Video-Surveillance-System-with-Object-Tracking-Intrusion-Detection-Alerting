"""
Detector Manager - Manages YOLOv8 object detection
"""
import asyncio
from typing import List, Dict, Optional, Tuple
import numpy as np
import cv2
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class Detection:
    """Detection result"""

    def __init__(self, bbox: List[float], confidence: float, class_id: int, class_name: str):
        self.bbox = bbox  # [x1, y1, x2, y2]
        self.confidence = confidence
        self.class_id = class_id
        self.class_name = class_name
        self.track_id: Optional[int] = None


class DetectorManager:
    """Manages object detection with YOLOv8"""

    def __init__(self):
        self.model = None
        self.device = None
        self.is_initialized = False
        self.class_names = []

    async def initialize(self):
        """Initialize the detection model"""
        try:
            logger.info("Initializing YOLOv8 detector...")

            # Import here to allow optional installation
            try:
                from ultralytics import YOLO
            except ImportError:
                logger.warning("ultralytics not installed, using mock detector")
                self.is_initialized = True
                return

            from app.core.config import settings

            # Load model
            model_name = settings.DETECTION_MODEL
            model_path = Path(settings.MODEL_PATH) / f"{model_name}.pt"

            if model_path.exists():
                self.model = YOLO(str(model_path))
            else:
                logger.info(f"Model not found at {model_path}, downloading {model_name}...")
                self.model = YOLO(model_name)
                # Save the model
                model_path.parent.mkdir(parents=True, exist_ok=True)
                self.model.save(str(model_path))

            # Set device
            self.device = settings.MODEL_DEVICE
            if self.device == "cuda":
                try:
                    import torch
                    if not torch.cuda.is_available():
                        logger.warning("CUDA not available, falling back to CPU")
                        self.device = "cpu"
                except ImportError:
                    logger.warning("PyTorch not installed, using CPU")
                    self.device = "cpu"

            # Get class names
            self.class_names = self.model.names

            self.is_initialized = True
            logger.info(f"YOLOv8 detector initialized on {self.device}")

        except Exception as e:
            logger.error(f"Error initializing detector: {e}")
            raise

    async def detect(
        self,
        frame: np.ndarray,
        confidence_threshold: float = 0.5,
        classes: Optional[List[int]] = None
    ) -> List[Detection]:
        """
        Detect objects in a frame

        Args:
            frame: Input frame
            confidence_threshold: Minimum confidence for detections
            classes: List of class IDs to detect (None = all classes)

        Returns:
            List of Detection objects
        """
        if not self.is_initialized or self.model is None:
            return []

        try:
            # Run inference
            results = self.model.predict(
                frame,
                conf=confidence_threshold,
                device=self.device,
                classes=classes,
                verbose=False
            )

            detections = []

            if len(results) > 0:
                result = results[0]

                # Extract boxes, scores, and class IDs
                boxes = result.boxes.xyxy.cpu().numpy()
                scores = result.boxes.conf.cpu().numpy()
                class_ids = result.boxes.cls.cpu().numpy().astype(int)

                for box, score, class_id in zip(boxes, scores, class_ids):
                    detection = Detection(
                        bbox=box.tolist(),
                        confidence=float(score),
                        class_id=int(class_id),
                        class_name=self.class_names[class_id]
                    )
                    detections.append(detection)

            return detections

        except Exception as e:
            logger.error(f"Error during detection: {e}")
            return []

    def draw_detections(
        self,
        frame: np.ndarray,
        detections: List[Detection],
        show_labels: bool = True,
        show_confidence: bool = True
    ) -> np.ndarray:
        """
        Draw detections on frame

        Args:
            frame: Input frame
            detections: List of detections
            show_labels: Whether to show class labels
            show_confidence: Whether to show confidence scores

        Returns:
            Frame with drawn detections
        """
        output = frame.copy()

        for det in detections:
            x1, y1, x2, y2 = map(int, det.bbox)

            # Color based on class
            color = self._get_color(det.class_id)

            # Draw bounding box
            cv2.rectangle(output, (x1, y1), (x2, y2), color, 2)

            # Draw label
            if show_labels or show_confidence:
                label_parts = []

                if det.track_id is not None:
                    label_parts.append(f"ID:{det.track_id}")

                if show_labels:
                    label_parts.append(det.class_name)

                if show_confidence:
                    label_parts.append(f"{det.confidence:.2f}")

                label = " ".join(label_parts)

                # Draw label background
                (text_width, text_height), _ = cv2.getTextSize(
                    label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
                )
                cv2.rectangle(
                    output,
                    (x1, y1 - text_height - 10),
                    (x1 + text_width, y1),
                    color,
                    -1
                )

                # Draw label text
                cv2.putText(
                    output,
                    label,
                    (x1, y1 - 5),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (255, 255, 255),
                    1
                )

        return output

    def _get_color(self, class_id: int) -> Tuple[int, int, int]:
        """Get color for a class ID"""
        # Generate consistent color based on class ID
        np.random.seed(class_id)
        return tuple(map(int, np.random.randint(0, 255, 3)))

    async def cleanup(self):
        """Cleanup resources"""
        logger.info("Cleaning up detector...")
        self.model = None
        self.is_initialized = False

    def get_status(self) -> dict:
        """Get detector status"""
        return {
            'initialized': self.is_initialized,
            'device': self.device,
            'model': 'yolov8' if self.model else None,
            'class_count': len(self.class_names)
        }

    def get_class_names(self) -> List[str]:
        """Get list of class names"""
        return list(self.class_names.values()) if self.class_names else []

    def get_class_id(self, class_name: str) -> Optional[int]:
        """Get class ID by name"""
        for id, name in self.class_names.items():
            if name.lower() == class_name.lower():
                return id
        return None
