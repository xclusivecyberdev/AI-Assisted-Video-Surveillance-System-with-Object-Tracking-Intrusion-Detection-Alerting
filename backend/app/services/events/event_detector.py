"""
Event Detection Engine - Detects various security events
"""
import numpy as np
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta
import logging
from shapely.geometry import Point, Polygon
from collections import defaultdict

from app.services.tracking.tracker_manager import Track
from app.services.detection.detector_manager import Detection
from app.models.zone import Zone, ZoneType
from app.models.event import EventType, EventSeverity

logger = logging.getLogger(__name__)


class EventDetector:
    """Detects security events based on tracks and zones"""

    def __init__(self):
        self.zone_cache: Dict[str, List[dict]] = {}  # camera_id -> zones
        self.track_history: Dict[str, Dict[int, dict]] = defaultdict(dict)  # camera_id -> track_id -> history
        self.active_events: Dict[str, dict] = {}  # event_id -> event data
        self.abandoned_objects: Dict[str, Dict[int, dict]] = defaultdict(dict)  # camera_id -> object_id -> data

    def update_zones(self, camera_id: str, zones: List[Zone]):
        """Update zones for a camera"""
        self.zone_cache[camera_id] = []

        for zone in zones:
            if not zone.is_active:
                continue

            zone_data = {
                'id': zone.id,
                'type': zone.zone_type,
                'polygon': Polygon(zone.coordinates),
                'loitering_threshold': zone.loitering_threshold,
                'crowd_threshold': zone.crowd_threshold,
                'object_classes': zone.object_classes,
                'alert_enabled': zone.alert_enabled
            }
            self.zone_cache[camera_id].append(zone_data)

    def detect_events(
        self,
        camera_id: str,
        tracks: List[Track],
        frame_id: int,
        frame_shape: Tuple[int, int]
    ) -> List[dict]:
        """
        Detect events in current frame

        Args:
            camera_id: Camera ID
            tracks: List of active tracks
            frame_id: Current frame number
            frame_shape: Frame dimensions (height, width)

        Returns:
            List of detected events
        """
        events = []

        zones = self.zone_cache.get(camera_id, [])

        if not zones:
            return events

        # Update track history
        for track in tracks:
            if track.track_id not in self.track_history[camera_id]:
                self.track_history[camera_id][track.track_id] = {
                    'first_seen': track.first_seen,
                    'zones_entered': set(),
                    'last_position': None
                }

            self.track_history[camera_id][track.track_id]['last_position'] = track.bbox
            self.track_history[camera_id][track.track_id]['last_seen'] = track.last_seen

        # Process each zone
        for zone in zones:
            zone_events = self._detect_zone_events(
                camera_id,
                zone,
                tracks,
                frame_id,
                frame_shape
            )
            events.extend(zone_events)

        # Clean up old track history
        self._cleanup_track_history(camera_id, tracks)

        return events

    def _detect_zone_events(
        self,
        camera_id: str,
        zone: dict,
        tracks: List[Track],
        frame_id: int,
        frame_shape: Tuple[int, int]
    ) -> List[dict]:
        """Detect events for a specific zone"""
        events = []

        zone_type = zone['type']
        polygon = zone['polygon']

        # Filter tracks in zone
        tracks_in_zone = []
        for track in tracks:
            if self._is_in_zone(track, polygon):
                # Check if object class matches zone filter
                if zone['object_classes'] and track.class_name not in zone['object_classes']:
                    continue
                tracks_in_zone.append(track)

        # Detect based on zone type
        if zone_type == ZoneType.RESTRICTED:
            events.extend(self._detect_intrusion(camera_id, zone, tracks_in_zone))

        elif zone_type == ZoneType.PERIMETER:
            events.extend(self._detect_perimeter_breach(camera_id, zone, tracks_in_zone))

        elif zone_type == ZoneType.LOITERING:
            events.extend(self._detect_loitering(camera_id, zone, tracks_in_zone))

        elif zone_type == ZoneType.CROWDING:
            events.extend(self._detect_crowd(camera_id, zone, tracks_in_zone))

        elif zone_type == ZoneType.COUNTING:
            events.extend(self._detect_line_crossing(camera_id, zone, tracks_in_zone))

        # Detect abandoned objects
        events.extend(self._detect_abandoned_objects(camera_id, zone, tracks, tracks_in_zone))

        return events

    def _detect_intrusion(self, camera_id: str, zone: dict, tracks: List[Track]) -> List[dict]:
        """Detect unauthorized entry into restricted zone"""
        events = []

        for track in tracks:
            event_key = f"{camera_id}_{zone['id']}_intrusion_{track.track_id}"

            # Check if already reported
            if event_key in self.active_events:
                continue

            # Create intrusion event
            event = {
                'event_id': event_key,
                'camera_id': camera_id,
                'zone_id': zone['id'],
                'event_type': EventType.INTRUSION,
                'severity': EventSeverity.HIGH,
                'description': f"Intrusion detected: {track.class_name} entered restricted zone",
                'object_class': track.class_name,
                'object_id': str(track.track_id),
                'bbox': track.bbox,
                'confidence': track.confidence,
                'timestamp': track.last_seen
            }

            events.append(event)
            self.active_events[event_key] = event

            logger.info(f"Intrusion detected in zone {zone['id']}: {track.class_name}")

        return events

    def _detect_perimeter_breach(self, camera_id: str, zone: dict, tracks: List[Track]) -> List[dict]:
        """Detect perimeter breach"""
        events = []

        for track in tracks:
            # Check if track just entered zone
            track_history = self.track_history[camera_id].get(track.track_id, {})
            zones_entered = track_history.get('zones_entered', set())

            if zone['id'] not in zones_entered:
                event_key = f"{camera_id}_{zone['id']}_perimeter_{track.track_id}"

                if event_key not in self.active_events:
                    event = {
                        'event_id': event_key,
                        'camera_id': camera_id,
                        'zone_id': zone['id'],
                        'event_type': EventType.PERIMETER_BREACH,
                        'severity': EventSeverity.MEDIUM,
                        'description': f"Perimeter breach: {track.class_name} crossed boundary",
                        'object_class': track.class_name,
                        'object_id': str(track.track_id),
                        'bbox': track.bbox,
                        'confidence': track.confidence,
                        'timestamp': track.last_seen
                    }

                    events.append(event)
                    self.active_events[event_key] = event

                # Mark zone as entered
                zones_entered.add(zone['id'])
                track_history['zones_entered'] = zones_entered

        return events

    def _detect_loitering(self, camera_id: str, zone: dict, tracks: List[Track]) -> List[dict]:
        """Detect loitering (stationary objects)"""
        events = []

        loitering_threshold = zone['loitering_threshold']

        for track in tracks:
            # Check if track has been in zone long enough and is stationary
            duration = track.get_duration()
            is_stationary = track.is_stationary()

            if duration >= loitering_threshold and is_stationary:
                event_key = f"{camera_id}_{zone['id']}_loitering_{track.track_id}"

                if event_key not in self.active_events:
                    event = {
                        'event_id': event_key,
                        'camera_id': camera_id,
                        'zone_id': zone['id'],
                        'event_type': EventType.LOITERING,
                        'severity': EventSeverity.MEDIUM,
                        'description': f"Loitering detected: {track.class_name} stationary for {duration:.0f}s",
                        'object_class': track.class_name,
                        'object_id': str(track.track_id),
                        'bbox': track.bbox,
                        'confidence': track.confidence,
                        'timestamp': track.last_seen,
                        'metadata': {'duration': duration}
                    }

                    events.append(event)
                    self.active_events[event_key] = event

                    logger.info(f"Loitering detected: {track.class_name} for {duration}s")

        return events

    def _detect_crowd(self, camera_id: str, zone: dict, tracks: List[Track]) -> List[dict]:
        """Detect crowd density"""
        events = []

        crowd_threshold = zone['crowd_threshold']
        person_count = sum(1 for track in tracks if track.class_name == 'person')

        if person_count >= crowd_threshold:
            event_key = f"{camera_id}_{zone['id']}_crowd"

            # Only create event if not recently triggered
            if event_key not in self.active_events or \
               (datetime.utcnow() - self.active_events[event_key]['timestamp']).seconds > 60:

                event = {
                    'event_id': event_key,
                    'camera_id': camera_id,
                    'zone_id': zone['id'],
                    'event_type': EventType.CROWD_DENSITY,
                    'severity': EventSeverity.MEDIUM if person_count < crowd_threshold * 1.5 else EventSeverity.HIGH,
                    'description': f"High crowd density: {person_count} people detected",
                    'object_class': 'person',
                    'bbox': None,
                    'confidence': 1.0,
                    'timestamp': datetime.utcnow(),
                    'metadata': {'count': person_count}
                }

                events.append(event)
                self.active_events[event_key] = event

                logger.info(f"Crowd detected in zone {zone['id']}: {person_count} people")

        return events

    def _detect_line_crossing(self, camera_id: str, zone: dict, tracks: List[Track]) -> List[dict]:
        """Detect objects crossing a counting line"""
        events = []

        for track in tracks:
            track_history = self.track_history[camera_id].get(track.track_id, {})
            zones_crossed = track_history.get('zones_crossed', set())

            if zone['id'] not in zones_crossed:
                event_key = f"{camera_id}_{zone['id']}_crossing_{track.track_id}"

                event_type = EventType.VEHICLE_COUNTING if 'vehicle' in track.class_name.lower() or 'car' in track.class_name.lower() else EventType.PERSON_COUNTING

                event = {
                    'event_id': event_key,
                    'camera_id': camera_id,
                    'zone_id': zone['id'],
                    'event_type': event_type,
                    'severity': EventSeverity.LOW,
                    'description': f"{track.class_name} crossed counting line",
                    'object_class': track.class_name,
                    'object_id': str(track.track_id),
                    'bbox': track.bbox,
                    'confidence': track.confidence,
                    'timestamp': track.last_seen
                }

                events.append(event)

                # Mark as crossed
                zones_crossed.add(zone['id'])
                track_history['zones_crossed'] = zones_crossed

        return events

    def _detect_abandoned_objects(
        self,
        camera_id: str,
        zone: dict,
        all_tracks: List[Track],
        zone_tracks: List[Track]
    ) -> List[dict]:
        """Detect abandoned objects (objects left behind)"""
        events = []

        # Track objects in zone
        current_objects = {track.track_id: track for track in zone_tracks}

        # Check existing abandoned object candidates
        for obj_id, obj_data in list(self.abandoned_objects[camera_id].items()):
            if obj_id in current_objects:
                # Still present, update time
                obj_data['last_seen'] = datetime.utcnow()
            else:
                # Object no longer present, remove from candidates
                del self.abandoned_objects[camera_id][obj_id]

        # Add new candidates
        for track in zone_tracks:
            if track.track_id not in self.abandoned_objects[camera_id]:
                self.abandoned_objects[camera_id][track.track_id] = {
                    'first_seen': track.first_seen,
                    'last_seen': track.last_seen,
                    'track': track
                }

        # Check for abandoned objects (stationary for long time)
        abandoned_threshold = 60  # 60 seconds

        for obj_id, obj_data in self.abandoned_objects[camera_id].items():
            duration = (datetime.utcnow() - obj_data['first_seen']).total_seconds()

            if duration >= abandoned_threshold:
                track = obj_data['track']

                # Check if object is truly stationary
                if track.is_stationary():
                    event_key = f"{camera_id}_{zone['id']}_abandoned_{obj_id}"

                    if event_key not in self.active_events:
                        event = {
                            'event_id': event_key,
                            'camera_id': camera_id,
                            'zone_id': zone['id'],
                            'event_type': EventType.ABANDONED_OBJECT,
                            'severity': EventSeverity.MEDIUM,
                            'description': f"Abandoned object detected: {track.class_name}",
                            'object_class': track.class_name,
                            'object_id': str(track.track_id),
                            'bbox': track.bbox,
                            'confidence': track.confidence,
                            'timestamp': datetime.utcnow(),
                            'metadata': {'duration': duration}
                        }

                        events.append(event)
                        self.active_events[event_key] = event

                        logger.info(f"Abandoned object detected: {track.class_name}")

        return events

    def _is_in_zone(self, track: Track, polygon: Polygon) -> bool:
        """Check if track is inside zone polygon"""
        # Get center point of bounding box
        x1, y1, x2, y2 = track.bbox
        center_x = (x1 + x2) / 2
        center_y = (y1 + y2) / 2

        point = Point(center_x, center_y)
        return polygon.contains(point)

    def _cleanup_track_history(self, camera_id: str, active_tracks: List[Track]):
        """Remove history for inactive tracks"""
        active_track_ids = {track.track_id for track in active_tracks}

        # Clean up track history
        for track_id in list(self.track_history[camera_id].keys()):
            if track_id not in active_track_ids:
                # Check if track was last seen more than 5 minutes ago
                history = self.track_history[camera_id][track_id]
                if 'last_seen' in history:
                    if (datetime.utcnow() - history['last_seen']).seconds > 300:
                        del self.track_history[camera_id][track_id]

    def clear_event(self, event_id: str):
        """Clear an active event"""
        if event_id in self.active_events:
            del self.active_events[event_id]

    def get_active_events(self) -> List[dict]:
        """Get all active events"""
        return list(self.active_events.values())
