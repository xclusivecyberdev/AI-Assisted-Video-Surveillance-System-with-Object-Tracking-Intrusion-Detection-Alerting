"""
Tracker Manager - Multi-object tracking using ByteTrack/DeepSORT
"""
import numpy as np
from typing import List, Dict, Optional
import logging
from collections import defaultdict, deque
from datetime import datetime

from app.services.detection.detector_manager import Detection

logger = logging.getLogger(__name__)


class Track:
    """Tracked object"""

    def __init__(self, track_id: int, detection: Detection, frame_id: int):
        self.track_id = track_id
        self.class_id = detection.class_id
        self.class_name = detection.class_name
        self.bbox = detection.bbox
        self.confidence = detection.confidence
        self.first_seen = datetime.utcnow()
        self.last_seen = datetime.utcnow()
        self.frame_id = frame_id
        self.age = 0
        self.hits = 1
        self.time_since_update = 0

        # Tracking history
        self.history = deque(maxlen=100)
        self.history.append({
            'bbox': detection.bbox,
            'frame_id': frame_id,
            'timestamp': self.last_seen
        })

        # State for loitering/stationary detection
        self.positions = deque(maxlen=30)  # Last 30 positions
        self.positions.append(self._get_center(detection.bbox))

    def update(self, detection: Detection, frame_id: int):
        """Update track with new detection"""
        self.bbox = detection.bbox
        self.confidence = detection.confidence
        self.last_seen = datetime.utcnow()
        self.frame_id = frame_id
        self.hits += 1
        self.time_since_update = 0

        self.history.append({
            'bbox': detection.bbox,
            'frame_id': frame_id,
            'timestamp': self.last_seen
        })

        self.positions.append(self._get_center(detection.bbox))

    def mark_missed(self):
        """Mark track as missed in current frame"""
        self.time_since_update += 1
        self.age += 1

    def is_stationary(self, threshold_pixels: float = 50) -> bool:
        """Check if object is stationary (for loitering detection)"""
        if len(self.positions) < 10:
            return False

        # Calculate movement variance
        positions = np.array(list(self.positions))
        std = np.std(positions, axis=0)
        movement = np.linalg.norm(std)

        return movement < threshold_pixels

    def get_duration(self) -> float:
        """Get track duration in seconds"""
        return (self.last_seen - self.first_seen).total_seconds()

    def _get_center(self, bbox: List[float]) -> np.ndarray:
        """Get center point of bounding box"""
        x1, y1, x2, y2 = bbox
        return np.array([(x1 + x2) / 2, (y1 + y2) / 2])

    def to_dict(self) -> dict:
        """Convert track to dictionary"""
        return {
            'track_id': self.track_id,
            'class_id': self.class_id,
            'class_name': self.class_name,
            'bbox': self.bbox,
            'confidence': self.confidence,
            'first_seen': self.first_seen.isoformat(),
            'last_seen': self.last_seen.isoformat(),
            'duration': self.get_duration(),
            'is_stationary': self.is_stationary()
        }


class SimpleTracker:
    """Simple IoU-based tracker (ByteTrack style)"""

    def __init__(self, max_age: int = 30, min_hits: int = 3, iou_threshold: float = 0.3):
        self.max_age = max_age
        self.min_hits = min_hits
        self.iou_threshold = iou_threshold
        self.next_id = 1
        self.tracks: Dict[int, Track] = {}

    def update(self, detections: List[Detection], frame_id: int) -> List[Track]:
        """
        Update tracks with new detections

        Args:
            detections: List of detections in current frame
            frame_id: Current frame number

        Returns:
            List of active tracks
        """
        # Predict - in simple tracker, just keep current positions
        for track in self.tracks.values():
            track.age += 1

        # Match detections to tracks
        matched_indices, unmatched_detections, unmatched_tracks = self._match(detections)

        # Update matched tracks
        for det_idx, track_id in matched_indices:
            self.tracks[track_id].update(detections[det_idx], frame_id)

        # Create new tracks for unmatched detections
        for det_idx in unmatched_detections:
            track = Track(self.next_id, detections[det_idx], frame_id)
            self.tracks[self.next_id] = track
            self.next_id += 1

        # Mark unmatched tracks as missed
        for track_id in unmatched_tracks:
            self.tracks[track_id].mark_missed()

        # Remove dead tracks
        tracks_to_remove = []
        for track_id, track in self.tracks.items():
            if track.time_since_update > self.max_age:
                tracks_to_remove.append(track_id)

        for track_id in tracks_to_remove:
            del self.tracks[track_id]

        # Return confirmed tracks
        confirmed_tracks = [
            track for track in self.tracks.values()
            if track.hits >= self.min_hits or track.time_since_update == 0
        ]

        return confirmed_tracks

    def _match(self, detections: List[Detection]) -> tuple:
        """Match detections to tracks using IoU"""
        if len(detections) == 0:
            return [], [], list(self.tracks.keys())

        if len(self.tracks) == 0:
            return [], list(range(len(detections))), []

        # Calculate IoU matrix
        iou_matrix = np.zeros((len(detections), len(self.tracks)))

        track_ids = list(self.tracks.keys())
        for d, det in enumerate(detections):
            for t, track_id in enumerate(track_ids):
                track = self.tracks[track_id]
                iou_matrix[d, t] = self._iou(det.bbox, track.bbox)

        # Simple greedy matching
        matched_indices = []
        unmatched_detections = list(range(len(detections)))
        unmatched_tracks = track_ids.copy()

        # Match highest IoU first
        while iou_matrix.size > 0 and iou_matrix.max() > self.iou_threshold:
            # Find best match
            max_idx = np.unravel_index(iou_matrix.argmax(), iou_matrix.shape)
            det_idx, track_idx = max_idx

            matched_indices.append((det_idx, track_ids[track_idx]))

            # Remove matched from unmatched lists
            if det_idx in unmatched_detections:
                unmatched_detections.remove(det_idx)
            if track_ids[track_idx] in unmatched_tracks:
                unmatched_tracks.remove(track_ids[track_idx])

            # Remove from matrix
            iou_matrix[det_idx, :] = 0
            iou_matrix[:, track_idx] = 0

        return matched_indices, unmatched_detections, unmatched_tracks

    def _iou(self, bbox1: List[float], bbox2: List[float]) -> float:
        """Calculate IoU between two bounding boxes"""
        x1_1, y1_1, x2_1, y2_1 = bbox1
        x1_2, y1_2, x2_2, y2_2 = bbox2

        # Intersection
        x1_i = max(x1_1, x1_2)
        y1_i = max(y1_1, y1_2)
        x2_i = min(x2_1, x2_2)
        y2_i = min(y2_1, y2_2)

        if x2_i < x1_i or y2_i < y1_i:
            return 0.0

        intersection = (x2_i - x1_i) * (y2_i - y1_i)

        # Union
        area1 = (x2_1 - x1_1) * (y2_1 - y1_1)
        area2 = (x2_2 - x1_2) * (y2_2 - y1_2)
        union = area1 + area2 - intersection

        return intersection / union if union > 0 else 0.0

    def get_track(self, track_id: int) -> Optional[Track]:
        """Get track by ID"""
        return self.tracks.get(track_id)

    def get_all_tracks(self) -> List[Track]:
        """Get all active tracks"""
        return list(self.tracks.values())

    def reset(self):
        """Reset tracker"""
        self.tracks.clear()
        self.next_id = 1


class TrackerManager:
    """Manages trackers for multiple cameras"""

    def __init__(self):
        self.trackers: Dict[str, SimpleTracker] = {}

    def get_tracker(self, camera_id: str) -> SimpleTracker:
        """Get or create tracker for camera"""
        if camera_id not in self.trackers:
            self.trackers[camera_id] = SimpleTracker()
        return self.trackers[camera_id]

    def update(self, camera_id: str, detections: List[Detection], frame_id: int) -> List[Track]:
        """Update tracker for camera"""
        tracker = self.get_tracker(camera_id)
        tracks = tracker.update(detections, frame_id)

        # Assign track IDs to detections
        for detection in detections:
            for track in tracks:
                if self._detection_matches_track(detection, track):
                    detection.track_id = track.track_id
                    break

        return tracks

    def _detection_matches_track(self, detection: Detection, track: Track) -> bool:
        """Check if detection matches track"""
        # Simple bbox match
        return detection.bbox == track.bbox

    def reset_tracker(self, camera_id: str):
        """Reset tracker for camera"""
        if camera_id in self.trackers:
            self.trackers[camera_id].reset()

    def remove_tracker(self, camera_id: str):
        """Remove tracker for camera"""
        if camera_id in self.trackers:
            del self.trackers[camera_id]

    def get_track_count(self, camera_id: str) -> int:
        """Get number of active tracks for camera"""
        if camera_id in self.trackers:
            return len(self.trackers[camera_id].tracks)
        return 0
