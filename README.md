# AI-Powered Video Surveillance System

A comprehensive, production-ready video surveillance system with real-time AI-powered object detection, multi-object tracking, intelligent event detection, and multi-channel alerting.

## 🌟 Features

### Core Capabilities
- **Multi-Camera Support**: Handle up to 32+ simultaneous RTSP camera streams
- **Real-time Object Detection**: YOLOv8-powered detection (people, vehicles, animals, etc.)
- **Multi-Object Tracking**: ByteTrack algorithm with persistent ID assignment
- **Intelligent Event Detection**:
  - Restricted zone intrusion
  - Perimeter breach detection
  - Loitering detection
  - Abandoned object detection
  - Crowd density monitoring
  - Vehicle/person counting
  - Unusual movement detection

### Monitoring & Alerting
- **Real-time Dashboard**: Live camera feeds with bounding boxes and tracking trails
- **Multi-Channel Notifications**:
  - Email alerts with thumbnails
  - SMS notifications (Twilio)
  - Push notifications (FCM)
  - Webhook integrations
- **Video Clip Extraction**: Automatic event clip generation with configurable pre/post buffers
- **Cloud Archival**: S3-compatible storage integration

### Analytics & Administration
- **Analytics Dashboards**:
  - Event heatmaps (hourly patterns)
  - Event frequency timelines
  - Camera health monitoring
  - Object counting statistics
- **Admin Panel**:
  - User role management (Admin, Operator, Viewer)
  - Camera configuration
  - Zone drawing and configuration
  - Event tuning and scheduling
  - Alert subscription management

## 🏗️ Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   RTSP      │────▶│   Backend   │────▶│  Frontend   │
│  Cameras    │     │  (FastAPI)  │     │   (Next.js) │
└─────────────┘     └─────────────┘     └─────────────┘
                           │
                           ├────▶ PostgreSQL (Events, Users, Config)
                           ├────▶ Redis (Cache, Real-time)
                           ├────▶ YOLOv8 (Object Detection)
                           ├────▶ ByteTrack (Object Tracking)
                           └────▶ S3/MinIO (Video Storage)
```

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- At least 8GB RAM (16GB recommended)
- GPU recommended but not required (CPU mode available)
- RTSP camera streams or test streams

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/yourusername/AI-Video-Surveillance-System.git
cd AI-Video-Surveillance-System
```

2. **Configure environment**
```bash
cp .env.example .env
# Edit .env with your settings
```

3. **Start the system**
```bash
# CPU mode
docker-compose up -d

# GPU mode (requires nvidia-docker)
docker-compose up -d
```

4. **Access the application**
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

### First-Time Setup

1. **Create admin user**
```bash
docker-compose exec backend python -c "
from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.models.user import User, UserRole

db = SessionLocal()
admin = User(
    email='admin@example.com',
    username='admin',
    hashed_password=get_password_hash('admin123'),
    full_name='System Administrator',
    role=UserRole.ADMIN,
    is_active=True
)
db.add(admin)
db.commit()
print('Admin user created: admin / admin123')
"
```

2. **Login**: Use credentials `admin` / `admin123`

3. **Add cameras**: Navigate to Admin Panel → Cameras → Add Camera

4. **Configure zones**: Select camera → Zones → Draw detection zones

5. **Setup alerts**: User Menu → Alert Subscriptions → Add Subscription

## 📚 Documentation

### Camera Configuration

Add cameras via API or Admin Panel:

```bash
curl -X POST http://localhost:8000/api/v1/cameras \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Front Door Camera",
    "rtsp_url": "rtsp://camera-ip:554/stream",
    "location": "Building A - Entrance",
    "detection_enabled": true,
    "tracking_enabled": true,
    "confidence_threshold": 0.5
  }'
```

### Zone Configuration

Zones are defined as polygons with coordinates:

```json
{
  "name": "Restricted Area",
  "zone_type": "restricted",
  "camera_id": "camera-uuid",
  "coordinates": [[100, 100], [500, 100], [500, 400], [100, 400]],
  "alert_enabled": true,
  "loitering_threshold": 30,
  "object_classes": ["person"]
}
```

**Zone Types:**
- `restricted`: No entry allowed
- `perimeter`: Border monitoring
- `counting`: Object counting at line
- `loitering`: Stationary object detection
- `crowding`: Crowd density alerts

### Alert Configuration

Configure multi-channel notifications:

```json
{
  "channel": "email",
  "contact": "security@company.com",
  "camera_ids": [],
  "event_types": ["intrusion", "perimeter_breach"],
  "min_severity": "medium",
  "schedule_enabled": true,
  "schedule_config": {
    "days": [1,2,3,4,5],
    "start_time": "09:00",
    "end_time": "18:00"
  }
}
```

## 🎯 API Reference

### Authentication
```bash
# Login
POST /api/v1/users/login
Content-Type: application/x-www-form-urlencoded
username=admin&password=admin123

# Response
{"access_token": "eyJ...", "token_type": "bearer"}
```

### Camera Management
```bash
# List cameras
GET /api/v1/cameras

# Get camera status
GET /api/v1/cameras/{camera_id}/status

# Start/Stop camera
POST /api/v1/cameras/{camera_id}/start
POST /api/v1/cameras/{camera_id}/stop
```

### Events
```bash
# List events with filters
GET /api/v1/events?camera_id=xxx&severity=high&is_acknowledged=false

# Acknowledge event
PUT /api/v1/events/{event_id}
{"is_acknowledged": true}
```

### Analytics
```bash
# Dashboard stats
GET /api/v1/analytics/dashboard

# Event timeline
GET /api/v1/analytics/events/timeline?days=7

# Camera health
GET /api/v1/analytics/cameras/health
```

See full API documentation at http://localhost:8000/docs

## 🔧 Configuration

### Model Selection

Choose YOLOv8 variant based on your hardware:

| Model | Speed | Accuracy | GPU RAM | Use Case |
|-------|-------|----------|---------|----------|
| yolov8n | Fastest | Good | 2GB | CPU, Multiple cameras |
| yolov8s | Fast | Better | 3GB | CPU/GPU, Standard |
| yolov8m | Medium | Great | 5GB | GPU, High accuracy |
| yolov8l | Slow | Excellent | 8GB | GPU, Critical |
| yolov8x | Slowest | Best | 12GB | GPU, Max accuracy |

Set in `.env`:
```bash
DETECTION_MODEL=yolov8n
MODEL_DEVICE=cpu  # or cuda for GPU
```

### GPU Support

Enable GPU acceleration:

1. Install nvidia-docker
2. Uncomment GPU section in docker-compose.yml
3. Set `MODEL_DEVICE=cuda` in .env

### Performance Tuning

Adjust these settings based on hardware:

```bash
# Process every Nth frame (1 = every frame, 2 = every other frame)
DETECTION_INTERVAL=1

# Max FPS per camera
FPS_LIMIT=15

# Frame resolution
FRAME_WIDTH=1280
FRAME_HEIGHT=720

# Max simultaneous cameras
MAX_CAMERAS=32
```

## 🐳 Deployment

### Production Deployment

1. **Update security settings**
```bash
# Generate secure secret key
openssl rand -hex 32

# Update .env
SECRET_KEY=generated-key-here
DEBUG=false
```

2. **Configure HTTPS** (use nginx/traefik reverse proxy)

3. **Enable cloud storage**
```bash
S3_ENABLED=true
S3_BUCKET=your-bucket
S3_ACCESS_KEY=xxx
S3_SECRET_KEY=xxx
```

4. **Setup monitoring** (optional)
- Add Prometheus/Grafana for metrics
- Configure log aggregation

### Model Optimization

Optimize YOLOv8 for production:

```bash
# Export to ONNX for faster inference
docker-compose exec backend python scripts/optimize_model.py

# Or use TensorRT (NVIDIA GPUs only)
docker-compose exec backend python scripts/optimize_model.py --tensorrt
```

## 🧪 Testing RTSP Streams

Test with public RTSP streams or create test stream:

```bash
# Using FFmpeg to create test stream from video file
ffmpeg -re -stream_loop -1 -i test_video.mp4 \
  -c:v libx264 -f rtsp rtsp://localhost:8554/test

# Or use VLC: Media → Stream → RTSP
```

Public test streams:
```
rtsp://wowzaec2demo.streamlock.net/vod/mp4:BigBuckBunny_115k.mp4
```

## 📊 Monitoring

### System Health

Monitor via API:
```bash
# Backend health
curl http://localhost:8000/health

# Camera status
curl http://localhost:8000/api/v1/cameras/{id}/status
```

### Logs

View logs:
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
```

## 🔒 Security Best Practices

1. **Change default credentials** immediately
2. **Use strong SECRET_KEY** (32+ characters random)
3. **Enable HTTPS** in production
4. **Restrict database access** (firewall rules)
5. **Regular security updates** (`docker-compose pull`)
6. **Implement rate limiting** (nginx/reverse proxy)
7. **Secure RTSP streams** (authentication)

## 🛠️ Troubleshooting

### Camera not connecting

```bash
# Test RTSP connection
ffplay rtsp://camera-ip:554/stream

# Check backend logs
docker-compose logs backend | grep -i camera
```

### High CPU usage

- Increase DETECTION_INTERVAL
- Reduce FPS_LIMIT
- Lower resolution (FRAME_WIDTH/HEIGHT)
- Use smaller model (yolov8n)

### Out of memory

- Reduce MAX_CAMERAS
- Lower frame resolution
- Increase DETECTION_INTERVAL
- Use GPU if available

## 📦 Tech Stack

- **Backend**: FastAPI, Python 3.11, SQLAlchemy
- **Frontend**: Next.js 14, React 18, TailwindCSS
- **AI/ML**: YOLOv8 (Ultralytics), PyTorch, OpenCV
- **Tracking**: ByteTrack (IoU-based)
- **Database**: PostgreSQL 15
- **Cache**: Redis 7
- **Storage**: S3-compatible (MinIO)
- **Deployment**: Docker, Docker Compose

## 🤝 Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create feature branch
3. Commit changes
4. Open pull request

## 📄 License

MIT License - see LICENSE file

## 🙏 Acknowledgments

- YOLOv8 by Ultralytics
- ByteTrack for multi-object tracking
- FastAPI framework
- Next.js framework

## 📞 Support

- Documentation: https://github.com/yourusername/surveillance-docs
- Issues: https://github.com/yourusername/surveillance-system/issues
- Email: support@example.com

---

**Built with ❤️ for intelligent video surveillance**
