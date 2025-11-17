# Deployment Guide

## Production Deployment

### Server Requirements

**Minimum Requirements (CPU Mode):**
- 4 CPU cores
- 16GB RAM
- 100GB SSD storage
- Ubuntu 20.04+ or similar

**Recommended Requirements (GPU Mode):**
- 8 CPU cores
- 32GB RAM
- 200GB SSD storage
- NVIDIA GPU with 8GB+ VRAM
- Ubuntu 20.04+ with CUDA 11.8+

### Pre-Deployment Checklist

- [ ] Server provisioned with required specs
- [ ] Docker and Docker Compose installed
- [ ] NVIDIA drivers installed (GPU mode)
- [ ] Domain name configured (optional)
- [ ] SSL certificate obtained (production)
- [ ] Firewall rules configured
- [ ] Backup strategy planned

## Step-by-Step Deployment

### 1. Server Setup

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/download/v2.24.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Add user to docker group
sudo usermod -aG docker $USER
```

### 2. GPU Setup (Optional)

```bash
# Install NVIDIA drivers
sudo apt install nvidia-driver-535

# Install nvidia-docker
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | sudo tee /etc/apt/sources.list.d/nvidia-docker.list

sudo apt update
sudo apt install -y nvidia-docker2
sudo systemctl restart docker

# Test GPU
docker run --rm --gpus all nvidia/cuda:11.8.0-base-ubuntu22.04 nvidia-smi
```

### 3. Application Setup

```bash
# Clone repository
git clone https://github.com/yourusername/surveillance-system.git
cd surveillance-system

# Create production environment file
cp .env.example .env

# Generate secure secret key
openssl rand -hex 32

# Edit .env file
nano .env
```

### 4. Configure Environment Variables

**Critical settings for production:**

```bash
# Security
SECRET_KEY=<generated-32-char-hex-key>
DEBUG=false

# Database (use strong password)
DATABASE_URL=postgresql://surveillance:<strong-password>@db:5432/surveillance

# API Settings
ALLOWED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com

# Model Settings (GPU)
MODEL_DEVICE=cuda
DETECTION_MODEL=yolov8s

# Email Notifications
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=<app-password>
SMTP_FROM_EMAIL=alerts@yourdomain.com

# S3 Storage
S3_ENABLED=true
S3_BUCKET=surveillance-clips
S3_ACCESS_KEY=<access-key>
S3_SECRET_KEY=<secret-key>
S3_ENDPOINT=https://s3.amazonaws.com
```

### 5. Start Services

```bash
# CPU mode
docker-compose up -d

# GPU mode (uncomment GPU section in docker-compose.yml first)
docker-compose up -d

# View logs
docker-compose logs -f

# Check status
docker-compose ps
```

### 6. Initialize Database

```bash
# Create admin user
docker-compose exec backend python /app/scripts/create_admin.py \
  --username admin \
  --password <secure-password> \
  --email admin@yourdomain.com \
  --fullname "System Administrator"
```

### 7. Configure Reverse Proxy (Nginx)

```nginx
# /etc/nginx/sites-available/surveillance

upstream backend {
    server 127.0.0.1:8000;
}

upstream frontend {
    server 127.0.0.1:3000;
}

# Redirect HTTP to HTTPS
server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;
    return 301 https://$server_name$request_uri;
}

# HTTPS Server
server {
    listen 443 ssl http2;
    server_name yourdomain.com www.yourdomain.com;

    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;

    # SSL Configuration
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_prefer_server_ciphers on;
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512;

    # Frontend
    location / {
        proxy_pass http://frontend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Backend API
    location /api {
        proxy_pass http://backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # WebSocket
    location /ws {
        proxy_pass http://backend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_read_timeout 86400;
    }

    # Rate limiting
    limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;

    location /api/v1/users/login {
        limit_req zone=api burst=5 nodelay;
        proxy_pass http://backend;
    }
}
```

Enable site:
```bash
sudo ln -s /etc/nginx/sites-available/surveillance /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### 8. SSL Certificate (Let's Encrypt)

```bash
# Install certbot
sudo apt install certbot python3-certbot-nginx

# Obtain certificate
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com

# Auto-renewal
sudo certbot renew --dry-run
```

### 9. Firewall Configuration

```bash
# UFW Firewall
sudo ufw allow 22/tcp   # SSH
sudo ufw allow 80/tcp   # HTTP
sudo ufw allow 443/tcp  # HTTPS
sudo ufw enable
```

### 10. Performance Optimization

**Optimize Models:**
```bash
# Convert to ONNX for faster CPU inference
docker-compose exec backend python /app/scripts/optimize_model.py \
  --model yolov8s \
  --format onnx

# Or TensorRT for GPU
docker-compose exec backend python /app/scripts/optimize_model.py \
  --model yolov8s \
  --format engine \
  --half
```

**System Tuning:**
```bash
# Increase file descriptors
echo "* soft nofile 65535" | sudo tee -a /etc/security/limits.conf
echo "* hard nofile 65535" | sudo tee -a /etc/security/limits.conf

# Increase shared memory for Docker
# Edit /etc/docker/daemon.json
{
  "default-shm-size": "2G"
}

sudo systemctl restart docker
```

## Monitoring & Maintenance

### Log Management

```bash
# Configure log rotation
sudo nano /etc/docker/daemon.json
{
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "10m",
    "max-file": "3"
  }
}
```

### Backups

**Database Backup:**
```bash
# Backup script
#!/bin/bash
BACKUP_DIR=/backup/postgres
mkdir -p $BACKUP_DIR
docker-compose exec -T db pg_dump -U surveillance surveillance | gzip > $BACKUP_DIR/backup_$(date +%Y%m%d_%H%M%S).sql.gz

# Keep only last 7 days
find $BACKUP_DIR -name "backup_*.sql.gz" -mtime +7 -delete
```

**Video Backup:**
```bash
# Sync to S3
aws s3 sync /var/lib/docker/volumes/surveillance_video_storage/_data s3://your-backup-bucket/videos/
```

### Monitoring

**Health Checks:**
```bash
# Create monitoring script
#!/bin/bash
curl -f http://localhost:8000/health || systemctl restart surveillance_backend
```

**Setup Cron Jobs:**
```cron
# Database backup daily at 2 AM
0 2 * * * /usr/local/bin/backup_db.sh

# Clean old clips weekly
0 3 * * 0 docker-compose exec backend python -c "from app.services.video.clip_extractor import ClipExtractor; import asyncio; asyncio.run(ClipExtractor().cleanup_old_clips())"

# Health check every 5 minutes
*/5 * * * * /usr/local/bin/health_check.sh
```

## Scaling

### Multiple Backend Instances

```yaml
# docker-compose.yml
services:
  backend:
    deploy:
      replicas: 3
    # ... rest of config
```

### Load Balancer

Use nginx or HAProxy to distribute camera processing across multiple backend instances.

## Security Hardening

1. **Change default credentials**
2. **Enable firewall** (UFW/iptables)
3. **Disable root login** (SSH)
4. **Keep system updated**
5. **Use fail2ban** for brute force protection
6. **Regular security audits**
7. **Monitor logs** for suspicious activity

## Troubleshooting

### High Memory Usage
```bash
# Reduce concurrent cameras
MAX_CAMERAS=16

# Lower resolution
FRAME_WIDTH=1280
FRAME_HEIGHT=720

# Increase detection interval
DETECTION_INTERVAL=2
```

### Slow Performance
```bash
# Use smaller model
DETECTION_MODEL=yolov8n

# Optimize model
docker-compose exec backend python scripts/optimize_model.py --model yolov8n --format onnx

# Enable GPU
MODEL_DEVICE=cuda
```

### Database Issues
```bash
# Rebuild database
docker-compose down -v
docker-compose up -d db
# Wait for db to be ready
docker-compose up -d
```

## Updates

```bash
# Pull latest code
git pull origin main

# Rebuild containers
docker-compose build

# Restart with new version
docker-compose down
docker-compose up -d

# Verify
docker-compose ps
docker-compose logs -f
```

## Support

For production support:
- Documentation: https://docs.example.com
- Email: support@example.com
- Enterprise support available
