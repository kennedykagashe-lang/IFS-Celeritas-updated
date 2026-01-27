# IFS Celeritas Deployment Guide

Complete step-by-step instructions for deploying IFS Celeritas to development, staging, and production environments.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Development Deployment](#development-deployment)
3. [Staging Deployment](#staging-deployment)
4. [Production Deployment](#production-deployment)
5. [Environment-Specific Configuration](#environment-specific-configuration)
6. [Database Setup](#database-setup)
7. [Post-Deployment Verification](#post-deployment-verification)
8. [Monitoring & Maintenance](#monitoring--maintenance)
9. [Troubleshooting](#troubleshooting)
10. [Rollback Procedures](#rollback-procedures)

---

## Prerequisites

### System Requirements

**Minimum Requirements:**
- CPU: 2 cores (4+ recommended for production)
- RAM: 2 GB (4+ recommended for production)
- Disk Space: 10 GB (20+ recommended for production)
- OS: Linux, macOS, or Windows with Python support

**Required Software:**
- Python 3.8 or higher
- pip (Python package manager)
- Git (for version control)
- PostgreSQL 12+ (for production, optional for dev)

### Verify Prerequisites

```bash
# Check Python version
python --version  # Should be 3.8+

# Check pip is available
pip --version

# Check Git is available
git --version

# Check PostgreSQL is available (production)
psql --version
```

### Create Deployment User (Production Only)

```bash
# Create non-root user for application
sudo useradd -m -s /bin/bash ifscms

# Give user sudo access (optional)
sudo usermod -aG sudo ifscms

# Switch to new user
sudo su - ifscms
```

---

## Development Deployment

For local development environment.

### Step 1: Clone Repository

```bash
# Clone the repository
git clone https://github.com/yourorg/ifs-celeritas.git
cd ifs-celeritas

# Create feature branch (optional)
git checkout -b feature/development
```

### Step 2: Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Linux/macOS:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
# Upgrade pip
pip install --upgrade pip

# Install requirements
pip install -r requirements.txt

# Verify installation
pip list | grep -E "fastapi|sqlalchemy|pydantic"
```

### Step 4: Configure Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with development values
nano .env  # Linux/macOS
# or
notepad .env  # Windows

# Key settings for development:
# ENVIRONMENT=development
# DEBUG=True
# DATABASE_URL=sqlite:///ifscms.db
# SECRET_KEY=dev-secret-key-change-for-production
# CORS_ORIGINS=http://localhost:3000,http://localhost:8080
```

### Step 5: Initialize Database

```bash
# The database will be auto-created on first run, but you can test:
python -c "from database import engine; engine.connect().close(); print('✅ Database connection successful')"

# Check if database file was created
ls -la ifscms.db  # Linux/macOS
# or
dir ifscms.db  # Windows
```

### Step 6: Run Application

```bash
# Start development server with auto-reload
uvicorn main:app --reload --host 127.0.0.1 --port 8000

# Output should show:
# INFO:     Uvicorn running on http://127.0.0.1:8000
# INFO:     Application startup complete
```

### Step 7: Verify Installation

```bash
# In another terminal, test health endpoint
curl http://localhost:8000/api/v1/health

# Should return:
# {"status":"healthy","timestamp":"..."}

# Access API documentation
# Open in browser: http://localhost:8000/docs (Swagger UI)
# Or: http://localhost:8000/redoc (ReDoc)
```

### Step 8: Run Tests

```bash
# Run all tests
pytest -v

# Run specific test file
pytest test_validators.py -v

# Run tests with coverage
pytest --cov=. --cov-report=html
```

---

## Staging Deployment

For pre-production testing environment.

### Step 1: Provision Server

```bash
# On your hosting provider (AWS, DigitalOcean, etc.)
# Create server with:
# - Python 3.8+
# - 4 GB RAM (recommended)
# - 20 GB SSD
# - Ubuntu 20.04 LTS (or equivalent)

# SSH into server
ssh -i /path/to/key.pem ubuntu@staging.yourdomain.com

# Update system packages
sudo apt update && sudo apt upgrade -y

# Install Python development tools
sudo apt install -y python3.10 python3-pip python3-venv \
  postgresql postgresql-contrib git nginx supervisor
```

### Step 2: Create Application User

```bash
# Create dedicated user for application
sudo useradd -m -s /bin/bash ifscms

# Switch to application user
sudo su - ifscms

# Verify we're in the right directory
pwd  # Should show /home/ifscms
```

### Step 3: Clone Repository

```bash
# Clone repository
git clone https://github.com/yourorg/ifs-celeritas.git
cd ifs-celeritas

# Checkout specific version/tag
git checkout v1.0.0  # or your desired version
```

### Step 4: Set Up Virtual Environment

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt

# Verify installation
python -c "import fastapi; print(f'FastAPI {fastapi.__version__}')"
```

### Step 5: Configure Database (PostgreSQL)

```bash
# Switch to root or use sudo
sudo -u postgres psql

# In PostgreSQL shell:
CREATE DATABASE ifscms;
CREATE USER ifscms_user WITH PASSWORD 'strong-password-here';
ALTER ROLE ifscms_user SET client_encoding TO 'utf8';
ALTER ROLE ifscms_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE ifscms_user SET default_transaction_deferrable TO on;
ALTER ROLE ifscms_user SET default_transaction_deferrable TO on;
GRANT ALL PRIVILEGES ON DATABASE ifscms TO ifscms_user;
\q
```

### Step 6: Configure Environment

```bash
# Copy environment file
cp .env.example .env

# Edit for staging
nano .env

# Key settings for staging:
# ENVIRONMENT=staging
# DEBUG=False
# DATABASE_URL=postgresql://ifscms_user:strong-password-here@localhost:5432/ifscms
# SECRET_KEY=<generate-new-strong-key>
# CORS_ORIGINS=https://staging.yourdomain.com
# LOG_LEVEL=INFO
# ENABLE_PERFORMANCE_MONITORING=True
```

### Step 7: Initialize Database

```bash
# Test database connection
python -c "from database import engine; engine.connect().close(); print('✅ DB connection successful')"

# Application will auto-create tables on startup
# Verify tables were created:
python -c "from database import Base; print('✅ Database schema ready')"
```

### Step 8: Run Tests

```bash
# Run full test suite
pytest -v --tb=short

# All tests should pass (or skip non-critical ones)
# Expected: X passed, Y skipped
```

### Step 9: Configure Gunicorn

Create `/home/ifscms/ifs-celeritas/gunicorn_config.py`:

```python
# Gunicorn configuration
import multiprocessing

# Server socket
bind = "127.0.0.1:8000"
backlog = 2048

# Worker processes
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = "uvicorn.workers.UvicornWorker"
worker_connections = 1000
timeout = 30
keepalive = 2

# Logging
accesslog = "/home/ifscms/ifs-celeritas/logs/access.log"
errorlog = "/home/ifscms/ifs-celeritas/logs/error.log"
loglevel = "info"

# Process naming
proc_name = "ifscms"

# Server mechanics
daemon = False
pidfile = "/run/ifscms.pid"
umask = 0
user = "ifscms"
group = "ifscms"
tmp_upload_dir = None

# SSL (if using SSL directly with Gunicorn)
keyfile = None
certfile = None
ssl_version = 2
cert_reqs = 0
ca_certs = None
do_handshake_on_connect = True
suppress_ragged_eof = True
```

### Step 10: Configure Systemd Service

Create `/etc/systemd/system/ifscms.service`:

```ini
[Unit]
Description=IFS Celeritas Management System
After=network.target postgresql.service

[Service]
Type=notify
User=ifscms
Group=ifscms
WorkingDirectory=/home/ifscms/ifs-celeritas
Environment="PATH=/home/ifscms/ifs-celeritas/venv/bin"

# Start command with Gunicorn
ExecStart=/home/ifscms/ifs-celeritas/venv/bin/gunicorn \
  --config gunicorn_config.py \
  --bind 127.0.0.1:8000 \
  main:app

ExecReload=/bin/kill -s HUP $MAINPID
KillMode=mixed
KillSignal=SIGTERM

# Restart policy
Restart=always
RestartSec=10
StartLimitInterval=60
StartLimitBurst=3

# Resource limits
LimitNOFILE=65535
LimitNPROC=65535

[Install]
WantedBy=multi-user.target
```

Enable and start the service:

```bash
# Reload systemd
sudo systemctl daemon-reload

# Enable service to start on boot
sudo systemctl enable ifscms

# Start service
sudo systemctl start ifscms

# Check status
sudo systemctl status ifscms

# View logs
sudo journalctl -u ifscms -f
```

### Step 11: Configure Nginx Reverse Proxy

Create `/etc/nginx/sites-available/ifscms`:

```nginx
upstream ifscms {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name staging.yourdomain.com;

    # Redirect HTTP to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name staging.yourdomain.com;

    # SSL certificates (use Let's Encrypt)
    ssl_certificate /etc/letsencrypt/live/staging.yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/staging.yourdomain.com/privkey.pem;

    # SSL configuration
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;

    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "no-referrer-when-downgrade" always;

    # Proxy settings
    location / {
        proxy_pass http://ifscms;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }

    # Logs
    access_log /var/log/nginx/ifscms_access.log;
    error_log /var/log/nginx/ifscms_error.log;
}
```

Enable the site:

```bash
# Create symlink
sudo ln -s /etc/nginx/sites-available/ifscms /etc/nginx/sites-enabled/

# Test nginx configuration
sudo nginx -t

# Reload nginx
sudo systemctl reload nginx
```

### Step 12: Set Up SSL Certificate

```bash
# Install certbot
sudo apt install -y certbot python3-certbot-nginx

# Get certificate (automatic)
sudo certbot certonly --nginx -d staging.yourdomain.com

# Auto-renewal (usually automatic)
sudo systemctl enable certbot.timer
sudo systemctl start certbot.timer
```

### Step 13: Verify Deployment

```bash
# Test health endpoint
curl https://staging.yourdomain.com/api/v1/health

# Check application logs
sudo journalctl -u ifscms -f

# Check Nginx logs
tail -f /var/log/nginx/ifscms_access.log
```

---

## Production Deployment

For live production environment.

### Step 1-3: Same as Staging (Provision Server, Create User, Clone Repository)

```bash
# Follow steps 1-3 from Staging Deployment
# But use production server details
```

### Step 4: Enhanced Virtual Environment

```bash
# Same as staging, but more strict
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt --no-cache-dir
pip install -r requirements-prod.txt  # Production-only packages
```

### Step 5: Production Database Setup

```bash
# PostgreSQL with enhanced security
sudo -u postgres psql

# In PostgreSQL shell:
CREATE DATABASE ifscms;
CREATE USER ifscms_user WITH ENCRYPTED PASSWORD 'very-strong-password-64-chars-minimum';
ALTER ROLE ifscms_user SET client_encoding TO 'utf8';
ALTER ROLE ifscms_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE ifscms_user SET timezone TO 'UTC';
GRANT CONNECT ON DATABASE ifscms TO ifscms_user;
GRANT USAGE ON SCHEMA public TO ifscms_user;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO ifscms_user;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO ifscms_user;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO ifscms_user;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO ifscms_user;
\q

# Enable PostgreSQL backups
sudo -u postgres pg_basebackup -D /var/backups/ifscms-base
```

### Step 6: Production Environment Configuration

```bash
# Set production environment
nano .env

# CRITICAL SETTINGS:
# ENVIRONMENT=production
# DEBUG=False
# SECRET_KEY=<64-character-random-key>
# DATABASE_URL=postgresql://ifscms_user:very-strong-password@localhost:5432/ifscms
# CORS_ORIGINS=https://yourdomain.com
# LOG_LEVEL=WARNING
# ENABLE_RATE_LIMITING=True
# ENABLE_PERFORMANCE_MONITORING=True
# ENABLE_BACKUPS=True

# Set restrictive permissions
chmod 600 .env
```

### Step 7: Production Database Initialization

```bash
# Verify connection with production database
python -c "from database import engine; print('✅ Production DB connection OK')"

# Verify all tables exist
python << 'EOF'
from database import engine, Base
from sqlalchemy import inspect

inspector = inspect(engine)
tables = inspector.get_table_names()
print(f"✅ Database has {len(tables)} tables")
for table in tables:
    cols = inspector.get_columns(table)
    print(f"   - {table} ({len(cols)} columns)")
EOF
```

### Step 8: Production Tests

```bash
# Run full test suite
pytest -v --tb=short --durations=10

# Run security checks
bandit -r . -ll

# Check dependencies for vulnerabilities
safety check

# All tests must pass!
```

### Step 9: Production Gunicorn Configuration

```bash
# Use more workers for production
# Create gunicorn_prod.py with:
# workers = multiprocessing.cpu_count() * 2 + 1  # More aggressive
# worker_class = "uvicorn.workers.UvicornWorker"
# max_requests = 1000  # Reload workers periodically
# max_requests_jitter = 50
```

### Step 10: Production Systemd Service

Same as staging, but add production-specific settings:

```ini
# Add to [Service] section:
StandardOutput=journal
StandardError=journal
SyslogIdentifier=ifscms

# Add resource limits:
LimitNOFILE=65535
LimitNPROC=65535

# Add nice value for process priority:
Nice=-5
```

### Step 11: Production Nginx Configuration

Enhanced for production:

```nginx
# Add rate limiting
limit_req_zone $binary_remote_addr zone=api_limit:10m rate=10r/s;
limit_req_zone $binary_remote_addr zone=auth_limit:10m rate=2r/s;

upstream ifscms {
    server 127.0.0.1:8000 fail_timeout=0;
    # Add more upstream servers for high availability
    # server 127.0.0.1:8001 fail_timeout=0;
    # server 127.0.0.1:8002 fail_timeout=0;
}

server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name yourdomain.com www.yourdomain.com;

    # SSL
    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;
    ssl_protocols TLSv1.3 TLSv1.2;
    ssl_ciphers HIGH:!aNULL:!MD5:!3DES;
    ssl_prefer_server_ciphers on;
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 10m;

    # HSTS
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;

    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    add_header Permissions-Policy "geolocation=(), microphone=(), camera=()" always;

    # Rate limiting
    location /api/v1/auth {
        limit_req zone=auth_limit burst=3 nodelay;
        proxy_pass http://ifscms;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }

    location /api/ {
        limit_req zone=api_limit burst=20 nodelay;
        proxy_pass http://ifscms;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }

    location / {
        proxy_pass http://ifscms;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }

    # Logs
    access_log /var/log/nginx/ifscms_access.log combined buffer=32k flush=5s;
    error_log /var/log/nginx/ifscms_error.log warn;
}
```

### Step 12: Production Backup Configuration

```bash
# Create backup script /home/ifscms/backup.sh
#!/bin/bash

BACKUP_DIR="/var/backups/ifscms"
RETENTION_DAYS=30
DATE=$(date +%Y%m%d_%H%M%S)

# Create backup directory
mkdir -p $BACKUP_DIR

# Backup database
pg_dump -U ifscms_user ifscms | gzip > $BACKUP_DIR/ifscms_$DATE.sql.gz

# Backup .env file (encrypted)
gpg --symmetric --cipher-algo AES256 -o $BACKUP_DIR/ifscms_env_$DATE.env.gpg .env

# Delete old backups
find $BACKUP_DIR -name "*.sql.gz" -mtime +$RETENTION_DAYS -delete
find $BACKUP_DIR -name "*.env.gpg" -mtime +$RETENTION_DAYS -delete

# Log backup
echo "Backup completed: $BACKUP_DIR/ifscms_$DATE.sql.gz" >> /var/log/ifscms_backup.log

# Make executable
chmod +x /home/ifscms/backup.sh

# Add to crontab for daily backups at 2 AM
# 0 2 * * * /home/ifscms/backup.sh >> /var/log/ifscms_backup.log 2>&1
```

### Step 13: Production Monitoring Setup

```bash
# Install monitoring tools
sudo apt install -y prometheus-node-exporter

# Configure application monitoring
# Add Prometheus metrics export to main.py
# Add health check endpoint: GET /api/v1/health
# Add metrics endpoint: GET /api/v1/metrics

# Configure alerting for:
# - Error rate > 1%
# - Response time > 1000ms
# - CPU usage > 80%
# - Memory usage > 80%
# - Disk usage > 85%
```

### Step 14: Start Production Application

```bash
# Reload systemd
sudo systemctl daemon-reload

# Enable on boot
sudo systemctl enable ifscms

# Start application
sudo systemctl start ifscms

# Verify running
sudo systemctl status ifscms

# Monitor logs
sudo journalctl -u ifscms -f
```

### Step 15: Production Health Check

```bash
# Verify application is running
curl https://yourdomain.com/api/v1/health

# Verify database connection
curl https://yourdomain.com/api/v1/admin/health -H "Authorization: Bearer $ADMIN_TOKEN"

# Check response times (should be < 500ms)
curl -w "Response time: %{time_total}s\n" https://yourdomain.com/api/v1/clients \
  -H "Authorization: Bearer $TOKEN"

# Verify SSL configuration
openssl s_client -connect yourdomain.com:443 -tls1_3

# All systems should be operational!
```

---

## Environment-Specific Configuration

### Development Configuration

```env
ENVIRONMENT=development
DEBUG=True
DATABASE_URL=sqlite:///ifscms.db
SECRET_KEY=dev-secret-key-insecure
CORS_ORIGINS=http://localhost:3000,http://localhost:8080
LOG_LEVEL=DEBUG
ENABLE_RATE_LIMITING=False
```

### Staging Configuration

```env
ENVIRONMENT=staging
DEBUG=False
DATABASE_URL=postgresql://user:password@localhost/ifscms
SECRET_KEY=<32-char-random-key>
CORS_ORIGINS=https://staging.yourdomain.com
LOG_LEVEL=INFO
ENABLE_RATE_LIMITING=True
```

### Production Configuration

```env
ENVIRONMENT=production
DEBUG=False
DATABASE_URL=postgresql://user:secure-password@prod-db:5432/ifscms
SECRET_KEY=<64-char-random-key>
CORS_ORIGINS=https://yourdomain.com
LOG_LEVEL=WARNING
ENABLE_RATE_LIMITING=True
ENABLE_BACKUPS=True
```

---

## Database Setup

### SQLite (Development Only)

```bash
# No setup required - automatically created
# File-based database at ./ifscms.db
# Suitable only for development/testing
```

### PostgreSQL (Production)

See Step 5 in Production Deployment section above.

### Database Verification

```bash
# Check tables
python << 'EOF'
from database import engine
from sqlalchemy import inspect

inspector = inspect(engine)
tables = inspector.get_table_names()
print(f"Tables: {', '.join(tables)}")
EOF

# Check user
python << 'EOF'
from models import User
from database import SessionLocal

db = SessionLocal()
users = db.query(User).all()
print(f"Total users: {len(users)}")
for user in users:
    print(f"  - {user.email} ({user.role})")
EOF
```

---

## Post-Deployment Verification

### Immediate (within 5 minutes)

```bash
# 1. Health check
curl https://yourdomain.com/api/v1/health

# 2. Database connection
curl https://yourdomain.com/api/v1/clients \
  -H "Authorization: Bearer $TOKEN"

# 3. Check logs for errors
grep ERROR logs/errors.log | tail -10

# 4. Verify no security warnings
grep "CRITICAL\|WARNING" logs/app.log | tail -10
```

### Short-term (within 1 hour)

```bash
# 1. Test all major endpoints
# - POST /api/v1/auth/token (login)
# - GET /api/v1/clients (list)
# - POST /api/v1/clients (create)
# - GET /api/v1/engagements (list)
# - POST /api/v1/time/entries (create)

# 2. Check performance
grep "response_time" logs/performance.log | head -20

# 3. Monitor error rate
ERROR_COUNT=$(grep ERROR logs/errors.log | wc -l)
echo "Errors in last hour: $ERROR_COUNT"
```

### Daily (first day)

- All endpoints tested with real data
- User workflows completed successfully
- Performance metrics within SLA
- No unaddressed errors in logs
- Database integrity verified

### Weekly (first week)

- Log rotation working
- Backups running successfully
- No memory leaks detected
- All monitoring alerts functional
- Security review completed

---

## Monitoring & Maintenance

### Daily Tasks

- Monitor application logs
- Check error rate (should be < 1%)
- Verify backups completed
- Review performance metrics
- Check disk space usage (should be < 80%)

### Weekly Tasks

- Review security logs
- Analyze user activity patterns
- Check database performance
- Update dependencies if critical patches
- Review and clean old logs

### Monthly Tasks

- Full security audit
- Database optimization
- Capacity planning
- Performance review
- Disaster recovery test

---

## Troubleshooting

See [DEPLOYMENT_CHECKLIST.md](DEPLOYMENT_CHECKLIST.md#common-issues--solutions) for detailed troubleshooting guide.

### Quick Diagnostics

```bash
# Application logs
sudo journalctl -u ifscms -n 50 --no-pager

# Nginx logs
tail -f /var/log/nginx/ifscms_error.log

# Database status
pg_isready -h localhost -U ifscms_user

# Port status
sudo netstat -tlnp | grep 8000

# Process status
ps aux | grep gunicorn
```

---

## Rollback Procedures

See [DEPLOYMENT_CHECKLIST.md](DEPLOYMENT_CHECKLIST.md#rollback-procedure) for detailed rollback instructions.

---

## Support & Resources

- API Documentation: `https://yourdomain.com/docs`
- GitHub Repository: `https://github.com/yourorg/ifs-celeritas`
- Issues/Bugs: Report via GitHub Issues
- Security: Report via security@yourdomain.com
