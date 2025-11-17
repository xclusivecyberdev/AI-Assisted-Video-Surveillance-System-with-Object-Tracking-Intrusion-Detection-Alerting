"""
Notification Manager - Handles SMS, Email, Push, and Webhook notifications
"""
import asyncio
from typing import Dict, List, Optional
from datetime import datetime
import logging
import aiohttp
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage

from app.core.config import settings

logger = logging.getLogger(__name__)


class NotificationManager:
    """Manages multi-channel notifications"""

    def __init__(self):
        self.smtp_client = None
        self.twilio_client = None
        self.fcm_client = None

    async def send_alert(
        self,
        channel: str,
        recipient: str,
        event_data: dict,
        media_paths: Optional[Dict[str, str]] = None
    ) -> bool:
        """
        Send alert through specified channel

        Args:
            channel: Notification channel (email, sms, push, webhook)
            recipient: Recipient address/number/url
            event_data: Event data to send
            media_paths: Optional paths to media files (thumbnail, clip)

        Returns:
            Success status
        """
        try:
            if channel == 'email':
                return await self._send_email(recipient, event_data, media_paths)
            elif channel == 'sms':
                return await self._send_sms(recipient, event_data)
            elif channel == 'push':
                return await self._send_push(recipient, event_data)
            elif channel == 'webhook':
                return await self._send_webhook(recipient, event_data, media_paths)
            else:
                logger.error(f"Unknown notification channel: {channel}")
                return False

        except Exception as e:
            logger.error(f"Error sending {channel} notification: {e}")
            return False

    async def _send_email(
        self,
        recipient: str,
        event_data: dict,
        media_paths: Optional[Dict[str, str]] = None
    ) -> bool:
        """Send email notification"""
        if not all([settings.SMTP_HOST, settings.SMTP_USER, settings.SMTP_PASSWORD]):
            logger.warning("SMTP settings not configured")
            return False

        try:
            # Create message
            msg = MIMEMultipart('related')
            msg['Subject'] = f"Security Alert: {event_data.get('event_type', 'Event Detected')}"
            msg['From'] = settings.SMTP_FROM_EMAIL or settings.SMTP_USER
            msg['To'] = recipient

            # Create HTML body
            html_body = self._create_email_html(event_data)
            msg.attach(MIMEText(html_body, 'html'))

            # Attach thumbnail if available
            if media_paths and 'thumbnail' in media_paths:
                try:
                    with open(media_paths['thumbnail'], 'rb') as f:
                        img = MIMEImage(f.read())
                        img.add_header('Content-ID', '<thumbnail>')
                        img.add_header('Content-Disposition', 'inline', filename='thumbnail.jpg')
                        msg.attach(img)
                except Exception as e:
                    logger.warning(f"Failed to attach thumbnail: {e}")

            # Send email
            await asyncio.get_event_loop().run_in_executor(
                None,
                self._send_smtp_message,
                msg,
                recipient
            )

            logger.info(f"Email sent to {recipient}")
            return True

        except Exception as e:
            logger.error(f"Error sending email: {e}")
            return False

    def _send_smtp_message(self, msg: MIMEMultipart, recipient: str):
        """Send SMTP message (blocking)"""
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)

    def _create_email_html(self, event_data: dict) -> str:
        """Create HTML email body"""
        severity_colors = {
            'low': '#4CAF50',
            'medium': '#FF9800',
            'high': '#F44336',
            'critical': '#B71C1C'
        }

        severity = event_data.get('severity', 'medium')
        color = severity_colors.get(severity, '#FF9800')

        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background-color: {color}; color: white; padding: 20px; text-align: center; }}
                .content {{ background-color: #f5f5f5; padding: 20px; }}
                .detail-row {{ padding: 10px 0; border-bottom: 1px solid #ddd; }}
                .label {{ font-weight: bold; color: #555; }}
                .value {{ color: #333; }}
                .thumbnail {{ max-width: 100%; margin: 20px 0; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Security Alert</h1>
                    <h2>{event_data.get('event_type', 'Event Detected').replace('_', ' ').title()}</h2>
                </div>
                <div class="content">
                    <div class="detail-row">
                        <span class="label">Severity:</span>
                        <span class="value">{severity.upper()}</span>
                    </div>
                    <div class="detail-row">
                        <span class="label">Camera:</span>
                        <span class="value">{event_data.get('camera_id', 'N/A')}</span>
                    </div>
                    <div class="detail-row">
                        <span class="label">Description:</span>
                        <span class="value">{event_data.get('description', 'N/A')}</span>
                    </div>
                    <div class="detail-row">
                        <span class="label">Time:</span>
                        <span class="value">{event_data.get('timestamp', datetime.utcnow())}</span>
                    </div>
                    <div class="detail-row">
                        <span class="label">Object Detected:</span>
                        <span class="value">{event_data.get('object_class', 'N/A')}</span>
                    </div>
                    <img class="thumbnail" src="cid:thumbnail" alt="Event Thumbnail" />
                </div>
            </div>
        </body>
        </html>
        """
        return html

    async def _send_sms(self, recipient: str, event_data: dict) -> bool:
        """Send SMS notification via Twilio"""
        if not all([settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN, settings.TWILIO_FROM_NUMBER]):
            logger.warning("Twilio settings not configured")
            return False

        try:
            # Import Twilio client
            from twilio.rest import Client

            if not self.twilio_client:
                self.twilio_client = Client(
                    settings.TWILIO_ACCOUNT_SID,
                    settings.TWILIO_AUTH_TOKEN
                )

            # Create message
            message_body = self._create_sms_message(event_data)

            # Send SMS
            message = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.twilio_client.messages.create(
                    body=message_body,
                    from_=settings.TWILIO_FROM_NUMBER,
                    to=recipient
                )
            )

            logger.info(f"SMS sent to {recipient}: {message.sid}")
            return True

        except ImportError:
            logger.warning("Twilio library not installed")
            return False
        except Exception as e:
            logger.error(f"Error sending SMS: {e}")
            return False

    def _create_sms_message(self, event_data: dict) -> str:
        """Create SMS message text"""
        event_type = event_data.get('event_type', 'Event').replace('_', ' ').title()
        severity = event_data.get('severity', 'medium').upper()
        description = event_data.get('description', 'Security event detected')
        camera = event_data.get('camera_id', 'Unknown')

        return f"SECURITY ALERT [{severity}]\n{event_type}\nCamera: {camera}\n{description}"

    async def _send_push(self, recipient: str, event_data: dict) -> bool:
        """Send push notification via FCM"""
        if not settings.FCM_SERVER_KEY:
            logger.warning("FCM settings not configured")
            return False

        try:
            url = "https://fcm.googleapis.com/fcm/send"

            headers = {
                'Authorization': f'key={settings.FCM_SERVER_KEY}',
                'Content-Type': 'application/json'
            }

            payload = {
                'to': recipient,
                'notification': {
                    'title': f"Security Alert: {event_data.get('event_type', 'Event').replace('_', ' ').title()}",
                    'body': event_data.get('description', 'Event detected'),
                    'icon': 'security_icon',
                    'sound': 'default',
                    'priority': 'high'
                },
                'data': {
                    'event_id': event_data.get('event_id', ''),
                    'camera_id': event_data.get('camera_id', ''),
                    'severity': event_data.get('severity', 'medium'),
                    'timestamp': str(event_data.get('timestamp', ''))
                }
            }

            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload, headers=headers) as response:
                    if response.status == 200:
                        logger.info(f"Push notification sent to {recipient}")
                        return True
                    else:
                        logger.error(f"Failed to send push notification: {response.status}")
                        return False

        except Exception as e:
            logger.error(f"Error sending push notification: {e}")
            return False

    async def _send_webhook(
        self,
        webhook_url: str,
        event_data: dict,
        media_paths: Optional[Dict[str, str]] = None
    ) -> bool:
        """Send webhook notification"""
        try:
            payload = {
                'event_id': event_data.get('event_id', ''),
                'camera_id': event_data.get('camera_id', ''),
                'event_type': event_data.get('event_type', ''),
                'severity': event_data.get('severity', ''),
                'description': event_data.get('description', ''),
                'object_class': event_data.get('object_class', ''),
                'timestamp': str(event_data.get('timestamp', '')),
                'bbox': event_data.get('bbox'),
                'confidence': event_data.get('confidence'),
                'media': {
                    'thumbnail': media_paths.get('thumbnail') if media_paths else None,
                    'clip': media_paths.get('clip') if media_paths else None
                }
            }

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    webhook_url,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as response:
                    if response.status in [200, 201, 202]:
                        logger.info(f"Webhook sent to {webhook_url}")
                        return True
                    else:
                        logger.error(f"Webhook failed: {response.status}")
                        return False

        except Exception as e:
            logger.error(f"Error sending webhook: {e}")
            return False

    async def send_test_notification(self, channel: str, recipient: str) -> bool:
        """Send a test notification"""
        test_event = {
            'event_id': 'test',
            'camera_id': 'test_camera',
            'event_type': 'test',
            'severity': 'low',
            'description': 'This is a test notification',
            'timestamp': datetime.utcnow()
        }

        return await self.send_alert(channel, recipient, test_event)
