"""
Video Stream Manager - Handles RTSP streams from IP cameras
"""
import asyncio
import cv2
import numpy as np
from typing import Dict, Optional, AsyncGenerator
from datetime import datetime
import logging
from collections import deque
import base64

from app.core.config import settings

logger = logging.getLogger(__name__)


class VideoStream:
    """Individual video stream handler"""

    def __init__(self, camera_id: str, rtsp_url: str):
        self.camera_id = camera_id
        self.rtsp_url = rtsp_url
        self.cap: Optional[cv2.VideoCapture] = None
        self.is_running = False
        self.last_frame = None
        self.last_frame_time = None
        self.error_count = 0
        self.max_errors = 10
        self.frame_buffer = deque(maxlen=settings.FPS_LIMIT * 60)  # 1 minute buffer
        self.frame_count = 0

    async def start(self):
        """Start the video stream"""
        try:
            logger.info(f"Starting stream for camera {self.camera_id}")
            self.cap = cv2.VideoCapture(self.rtsp_url)

            # Set buffer size to reduce latency
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 3)

            # Set resolution
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, settings.FRAME_WIDTH)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, settings.FRAME_HEIGHT)

            if not self.cap.isOpened():
                raise Exception(f"Failed to open stream: {self.rtsp_url}")

            self.is_running = True
            self.error_count = 0
            logger.info(f"Stream started successfully for camera {self.camera_id}")

        except Exception as e:
            logger.error(f"Error starting stream for camera {self.camera_id}: {e}")
            raise

    async def read_frame(self) -> Optional[np.ndarray]:
        """Read a frame from the stream"""
        if not self.is_running or not self.cap:
            return None

        try:
            ret, frame = self.cap.read()

            if not ret:
                self.error_count += 1
                logger.warning(f"Failed to read frame from camera {self.camera_id}")

                if self.error_count >= self.max_errors:
                    logger.error(f"Max errors reached for camera {self.camera_id}, stopping stream")
                    await self.stop()
                return None

            self.error_count = 0
            self.last_frame = frame
            self.last_frame_time = datetime.utcnow()
            self.frame_count += 1

            # Add to buffer for clip extraction
            self.frame_buffer.append({
                'frame': frame.copy(),
                'timestamp': self.last_frame_time
            })

            return frame

        except Exception as e:
            logger.error(f"Error reading frame from camera {self.camera_id}: {e}")
            self.error_count += 1
            return None

    async def stop(self):
        """Stop the video stream"""
        logger.info(f"Stopping stream for camera {self.camera_id}")
        self.is_running = False

        if self.cap:
            self.cap.release()
            self.cap = None

    def get_buffered_frames(self, seconds: int) -> list:
        """Get frames from buffer for the last N seconds"""
        if not self.frame_buffer:
            return []

        target_time = datetime.utcnow()
        frames = []

        for item in reversed(self.frame_buffer):
            if (target_time - item['timestamp']).total_seconds() <= seconds:
                frames.insert(0, item)
            else:
                break

        return frames


class StreamManager:
    """Manages all video streams"""

    def __init__(self):
        self.streams: Dict[str, VideoStream] = {}
        self.processing_tasks: Dict[str, asyncio.Task] = {}
        self.event_queue = asyncio.Queue()

    async def add_stream(self, camera_id: str, rtsp_url: str) -> bool:
        """Add and start a new video stream"""
        try:
            if camera_id in self.streams:
                logger.warning(f"Stream already exists for camera {camera_id}")
                return False

            stream = VideoStream(camera_id, rtsp_url)
            await stream.start()

            self.streams[camera_id] = stream

            # Start processing task
            task = asyncio.create_task(self._process_stream(camera_id))
            self.processing_tasks[camera_id] = task

            return True

        except Exception as e:
            logger.error(f"Error adding stream for camera {camera_id}: {e}")
            return False

    async def remove_stream(self, camera_id: str) -> bool:
        """Remove and stop a video stream"""
        try:
            if camera_id not in self.streams:
                return False

            # Stop processing task
            if camera_id in self.processing_tasks:
                self.processing_tasks[camera_id].cancel()
                del self.processing_tasks[camera_id]

            # Stop stream
            await self.streams[camera_id].stop()
            del self.streams[camera_id]

            logger.info(f"Stream removed for camera {camera_id}")
            return True

        except Exception as e:
            logger.error(f"Error removing stream for camera {camera_id}: {e}")
            return False

    async def _process_stream(self, camera_id: str):
        """Process frames from a stream"""
        stream = self.streams.get(camera_id)
        if not stream:
            return

        frame_interval = 1.0 / settings.FPS_LIMIT
        detection_counter = 0

        while stream.is_running:
            try:
                frame = await stream.read_frame()

                if frame is None:
                    await asyncio.sleep(0.1)
                    continue

                # Process every Nth frame for detection
                detection_counter += 1
                should_detect = detection_counter % settings.DETECTION_INTERVAL == 0

                # Queue frame for AI processing
                if should_detect:
                    await self.event_queue.put({
                        'camera_id': camera_id,
                        'frame': frame,
                        'timestamp': datetime.utcnow(),
                        'frame_number': stream.frame_count
                    })

                # Control frame rate
                await asyncio.sleep(frame_interval)

            except asyncio.CancelledError:
                logger.info(f"Processing task cancelled for camera {camera_id}")
                break
            except Exception as e:
                logger.error(f"Error processing stream for camera {camera_id}: {e}")
                await asyncio.sleep(1)

    async def stream_processed_frames(self, camera_id: str) -> AsyncGenerator:
        """Stream processed frames with detections to WebSocket clients"""
        stream = self.streams.get(camera_id)
        if not stream:
            return

        while stream.is_running:
            if stream.last_frame is not None:
                # Encode frame to JPEG
                _, buffer = cv2.imencode('.jpg', stream.last_frame)
                frame_base64 = base64.b64encode(buffer).decode('utf-8')

                yield {
                    'camera_id': camera_id,
                    'frame': frame_base64,
                    'timestamp': stream.last_frame_time.isoformat() if stream.last_frame_time else None,
                    'frame_number': stream.frame_count
                }

            await asyncio.sleep(1.0 / settings.FPS_LIMIT)

    async def event_stream(self) -> AsyncGenerator:
        """Stream events to WebSocket clients"""
        while True:
            try:
                event = await asyncio.wait_for(self.event_queue.get(), timeout=1.0)
                yield event
            except asyncio.TimeoutError:
                continue

    async def stop_all_streams(self):
        """Stop all active streams"""
        logger.info("Stopping all streams...")

        for camera_id in list(self.streams.keys()):
            await self.remove_stream(camera_id)

        logger.info("All streams stopped")

    def get_stream(self, camera_id: str) -> Optional[VideoStream]:
        """Get a stream by camera ID"""
        return self.streams.get(camera_id)

    def get_active_stream_count(self) -> int:
        """Get number of active streams"""
        return len(self.streams)

    def get_stream_status(self, camera_id: str) -> dict:
        """Get status of a specific stream"""
        stream = self.streams.get(camera_id)

        if not stream:
            return {'status': 'not_found'}

        return {
            'status': 'active' if stream.is_running else 'inactive',
            'frame_count': stream.frame_count,
            'error_count': stream.error_count,
            'last_frame_time': stream.last_frame_time.isoformat() if stream.last_frame_time else None,
            'buffer_size': len(stream.frame_buffer)
        }
