"""
Video Clip Extractor - Extracts video clips for events
"""
import cv2
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, List
import logging
import asyncio

from app.core.config import settings

logger = logging.getLogger(__name__)


class ClipExtractor:
    """Extracts video clips from frame buffers"""

    def __init__(self):
        self.storage_path = Path(settings.VIDEO_STORAGE_PATH)
        self.storage_path.mkdir(parents=True, exist_ok=True)

    async def extract_clip(
        self,
        camera_id: str,
        event_id: str,
        frames: List[dict],
        duration: Optional[int] = None
    ) -> Optional[str]:
        """
        Extract video clip from frame buffer

        Args:
            camera_id: Camera ID
            event_id: Event ID
            frames: List of frame dictionaries with 'frame' and 'timestamp'
            duration: Clip duration in seconds (default from settings)

        Returns:
            Path to saved clip or None
        """
        if not frames:
            logger.warning("No frames to extract")
            return None

        duration = duration or settings.CLIP_DURATION

        try:
            # Create camera directory
            camera_dir = self.storage_path / camera_id
            camera_dir.mkdir(exist_ok=True)

            # Generate filename
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            filename = f"{event_id}_{timestamp}.mp4"
            output_path = camera_dir / filename

            # Get video properties from first frame
            first_frame = frames[0]['frame']
            height, width = first_frame.shape[:2]
            fps = settings.FPS_LIMIT

            # Create video writer
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            writer = cv2.VideoWriter(
                str(output_path),
                fourcc,
                fps,
                (width, height)
            )

            # Write frames
            for frame_data in frames:
                writer.write(frame_data['frame'])

            writer.release()

            logger.info(f"Clip saved: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Error extracting clip: {e}")
            return None

    async def extract_thumbnail(
        self,
        frame: np.ndarray,
        camera_id: str,
        event_id: str
    ) -> Optional[str]:
        """
        Extract thumbnail from frame

        Args:
            frame: Frame to extract from
            camera_id: Camera ID
            event_id: Event ID

        Returns:
            Path to saved thumbnail or None
        """
        try:
            # Create camera directory
            camera_dir = self.storage_path / camera_id / "thumbnails"
            camera_dir.mkdir(parents=True, exist_ok=True)

            # Generate filename
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            filename = f"{event_id}_{timestamp}.jpg"
            output_path = camera_dir / filename

            # Resize if needed
            max_width = 640
            height, width = frame.shape[:2]

            if width > max_width:
                scale = max_width / width
                new_width = max_width
                new_height = int(height * scale)
                frame = cv2.resize(frame, (new_width, new_height))

            # Save thumbnail
            cv2.imwrite(str(output_path), frame, [cv2.IMWRITE_JPEG_QUALITY, 85])

            logger.info(f"Thumbnail saved: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Error extracting thumbnail: {e}")
            return None

    async def cleanup_old_clips(self, days: Optional[int] = None):
        """
        Clean up old video clips

        Args:
            days: Number of days to retain (default from settings)
        """
        days = days or settings.VIDEO_RETENTION_DAYS

        try:
            cutoff_time = datetime.utcnow() - timedelta(days=days)

            for camera_dir in self.storage_path.iterdir():
                if not camera_dir.is_dir():
                    continue

                for clip_file in camera_dir.glob("*.mp4"):
                    file_time = datetime.fromtimestamp(clip_file.stat().st_mtime)

                    if file_time < cutoff_time:
                        clip_file.unlink()
                        logger.info(f"Deleted old clip: {clip_file}")

                # Clean thumbnails
                thumbnail_dir = camera_dir / "thumbnails"
                if thumbnail_dir.exists():
                    for thumb_file in thumbnail_dir.glob("*.jpg"):
                        file_time = datetime.fromtimestamp(thumb_file.stat().st_mtime)

                        if file_time < cutoff_time:
                            thumb_file.unlink()

            logger.info(f"Cleaned up clips older than {days} days")

        except Exception as e:
            logger.error(f"Error cleaning up clips: {e}")

    async def upload_to_cloud(self, local_path: str) -> Optional[str]:
        """
        Upload clip to cloud storage (S3/MinIO)

        Args:
            local_path: Local path to clip

        Returns:
            Cloud URL or None
        """
        if not settings.S3_ENABLED:
            return None

        try:
            # Import boto3 here to make it optional
            import boto3
            from botocore.client import Config

            s3_client = boto3.client(
                's3',
                endpoint_url=settings.S3_ENDPOINT,
                aws_access_key_id=settings.S3_ACCESS_KEY,
                aws_secret_access_key=settings.S3_SECRET_KEY,
                config=Config(signature_version='s3v4')
            )

            # Upload file
            file_path = Path(local_path)
            key = f"clips/{file_path.parent.name}/{file_path.name}"

            await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: s3_client.upload_file(
                    str(local_path),
                    settings.S3_BUCKET,
                    key
                )
            )

            # Generate URL
            url = f"{settings.S3_ENDPOINT}/{settings.S3_BUCKET}/{key}"

            logger.info(f"Uploaded to cloud: {url}")
            return url

        except ImportError:
            logger.warning("boto3 not installed, skipping cloud upload")
            return None
        except Exception as e:
            logger.error(f"Error uploading to cloud: {e}")
            return None
