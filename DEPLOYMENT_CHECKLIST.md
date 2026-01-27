# IFS Celeritas Deployment Checklist

## Pre-Deployment Verification

### 1. Environment Setup

- [ ] Python 3.8+ installed and verified
  ```bash
  python --version  # Should be 3.8+
  ```

- [ ] Virtual environment created and activated
  ```bash
  python -m venv venv
  source venv/bin/activate  # Linux/Mac
  venv\Scripts\activate     # Windows
  ```

- [ ] All dependencies installed
  ```bash
  pip install -r requirements.txt
  ```

- [ ] `.env` file created with all required variables
  ```bash
  cp .env.example .env
  # Edit .env with actual values
  ```

### 2. Database Setup

- [ ] Database URL configured correctly in `.env`
  - [ ] Development: SQLite `sqlite:///ifscms.db`
  - [ ] Production: PostgreSQL `postgresql://user:password@host:port/dbname`

- [ ] Database connection tested
  ```bash
  python -c "from database import engine; engine.connect().close()"
  ```

- [ ] Database tables auto-created (verified in logs)
  ```bash
  python -c "from main import app; print('Tables created on startup')"
  ```

- [ ] Initial admin user seeded (check logs for confirmation)
  ```bash
  # Should see: "Admin user 'admin@example.com' created successfully"
  ```

- [ ] Database permissions correct (development only)
  ```bash
  ls -la ifscms.db  # Verify readable/writable
  ```

### 3. Security Configuration

- [ ] `SECRET_KEY` set to strong random value (min 32 characters)
  ```bash
  python -c "import secrets; print(secrets.token_urlsafe(32))"
  ```

- [ ] `SECRET_KEY` different between environments
  - [ ] Development: Can use default for local testing
  - [ ] Staging: Must be unique strong value
  - [ ] Production: Must be unique strong value (CRITICAL)

- [ ] JWT token configuration verified
  - [ ] `ACCESS_TOKEN_EXPIRE_MINUTES`: 30 (default)
  - [ ] `ALGORITHM`: HS256 (default)
  - [ ] Test token generation: `POST /api/v1/auth/token`

- [ ] CORS configuration reviewed
  - [ ] Development: `CORS_ORIGINS` includes `localhost:3000`
  - [ ] Staging: `CORS_ORIGINS` includes staging domain
  - [ ] Production: `CORS_ORIGINS` restricted to client domain only

- [ ] Password hashing verified
  ```bash
  python -c "from security import get_password_hash; print(get_password_hash('test')[:20])"
  ```

### 4. Logging Configuration

- [ ] Log directory created and writable
  ```bash
  mkdir -p logs
  chmod 755 logs  # Linux/Mac
  ```

- [ ] Log files configured (5 rotating files)
  - [ ] `logs/app.log` - All events
  - [ ] `logs/errors.log` - Errors only
  - [ ] `logs/access.log` - HTTP requests
  - [ ] `logs/auth.log` - Auth events
  - [ ] `logs/performance.log` - Performance metrics

- [ ] Log rotation configured
  - [ ] Max file size: 10 MB
  - [ ] Backup count: 5
  - [ ] Format: Detailed (includes timestamp, level, module)

- [ ] Log cleanup scheduled (for production)
  ```bash
  # Logs older than 30 days should be automatically deleted
  # Verify in LogStatistics.clear_old_logs()
  ```

### 5. Performance & Monitoring

- [ ] Performance monitoring enabled
  ```bash
  # Test PerformanceMonitor is recording metrics
  curl http://localhost:8000/api/v1/clients -H "Authorization: Bearer $TOKEN"
  # Check logs/performance.log for entry
  ```

- [ ] Health check endpoint verified
  ```bash
  curl http://localhost:8000/api/v1/health
  # Should return {status: "healthy", ...}
  ```

- [ ] Rate limiting verified
  ```bash
  # Test /api/v1/auth/token endpoint (should rate limit after 5 attempts)
  for i in {1..6}; do
    curl -X POST http://localhost:8000/api/v1/auth/token \
      -d "username=test&password=wrong"
  done
  # 6th request should return 429 Too Many Requests
  ```

- [ ] Request validation working
  ```bash
  # Test invalid input handling
  curl -X POST http://localhost:8000/api/v1/clients \
    -H "Content-Type: application/json" \
    -d '{"name": "", "email": "invalid"}'
  # Should return 400 Bad Request with validation errors
  ```

### 6. API Endpoints

#### Authentication
- [ ] Login endpoint working
  ```bash
  curl -X POST http://localhost:8000/api/v1/auth/token \
    -H "Content-Type: application/x-www-form-urlencoded" \
    -d "username=admin@example.com&password=admin123"
  ```

- [ ] Token refresh working (if implemented)
  ```bash
  curl http://localhost:8000/api/v1/auth/me \
    -H "Authorization: Bearer $TOKEN"
  ```

#### Clients
- [ ] Create client endpoint: `POST /api/v1/clients`
- [ ] List clients endpoint: `GET /api/v1/clients`
- [ ] Get client endpoint: `GET /api/v1/clients/{client_id}`
- [ ] Update client endpoint: `PATCH /api/v1/clients/{client_id}` (if implemented)
- [ ] Delete client endpoint: `DELETE /api/v1/clients/{client_id}`
- [ ] List client engagements: `GET /api/v1/clients/{client_id}/engagements`

#### Engagements
- [ ] Create engagement endpoint: `POST /api/v1/engagements`
- [ ] List engagements endpoint: `GET /api/v1/engagements`
- [ ] Get engagement endpoint: `GET /api/v1/engagements/{engagement_id}`
- [ ] Update engagement endpoint: `PATCH /api/v1/engagements/{engagement_id}` (if implemented)

#### Time & Billing
- [ ] Create time entry endpoint: `POST /api/v1/time/entries`
- [ ] List time entries endpoint: `GET /api/v1/time/entries`
- [ ] Approve time entries endpoint: `POST /api/v1/time/entries/approve`

#### Admin
- [ ] Get all users endpoint: `GET /api/v1/admin/users` (Admin only)
- [ ] Get user details endpoint: `GET /api/v1/admin/users/{user_id}` (Admin only)
- [ ] Create user endpoint: `POST /api/v1/admin/users` (Admin only)

### 7. Error Handling

- [ ] 400 Bad Request - Invalid input
  ```bash
  curl -X POST http://localhost:8000/api/v1/clients \
    -H "Content-Type: application/json" \
    -d '{"name": "", "email": "test@example.com"}'
  ```

- [ ] 401 Unauthorized - Missing token
  ```bash
  curl http://localhost:8000/api/v1/clients
  ```

- [ ] 403 Forbidden - Insufficient permissions
  ```bash
  # Login as non-admin user, attempt admin endpoint
  curl http://localhost:8000/api/v1/admin/users \
    -H "Authorization: Bearer $NON_ADMIN_TOKEN"
  ```

- [ ] 404 Not Found - Resource doesn't exist
  ```bash
  curl http://localhost:8000/api/v1/clients/nonexistent
  ```

- [ ] 409 Conflict - Business logic violation
  ```bash
  # Create two clients with same name/email
  curl -X POST http://localhost:8000/api/v1/clients \
    -H "Authorization: Bearer $TOKEN" \
    -d '{"name": "Test", "email": "test@example.com"}'
  # Second request should return 409
  ```

- [ ] 429 Too Many Requests - Rate limit exceeded
  ```bash
  # Hit endpoint > 100 times in 1 minute
  ```

- [ ] 500 Internal Server Error - Server error
  ```bash
  # Check logs/errors.log for details
  tail -f logs/errors.log
  ```

### 8. Testing

- [ ] Unit tests pass
  ```bash
  pytest test_validators.py test_auth_integration.py test_clients_integration.py test_error_handling.py -v
  ```

- [ ] Test database setup working
  ```bash
  # Tests should create in-memory SQLite database
  pytest --tb=short
  ```

- [ ] No syntax errors
  ```bash
  python -m py_compile main.py auth.py clients.py audit.py time_billing.py
  python -m py_compile logging_config.py monitoring.py error_handling.py
  python -m py_compile input_validation.py rate_limiting.py
  ```

- [ ] Import all modules successfully
  ```bash
  python -c "import main, auth, clients, audit, time_billing, logging_config, monitoring"
  ```

### 9. Documentation

- [ ] API documentation accessible
  ```bash
  # Visit http://localhost:8000/docs (Swagger UI)
  # Visit http://localhost:8000/redoc (ReDoc)
  ```

- [ ] All endpoints documented with descriptions
- [ ] All models documented with field descriptions
- [ ] Example requests/responses provided

- [ ] README.md updated
  - [ ] Installation instructions
  - [ ] Configuration instructions
  - [ ] Running instructions
  - [ ] Testing instructions
  - [ ] Deployment instructions

- [ ] LOGGING_GUIDE.md reviewed
  - [ ] Log file locations
  - [ ] Log analysis commands
  - [ ] Troubleshooting section

- [ ] API_TESTS.md reviewed
  - [ ] All cURL examples tested
  - [ ] Error scenarios documented

### 10. Production-Specific Checks (Production Only)

- [ ] HTTPS/TLS enabled
  ```bash
  # Verify certificate is valid
  openssl x509 -in /path/to/cert.pem -text -noout
  ```

- [ ] Database backups configured
  ```bash
  # For PostgreSQL: pg_dump scheduled daily
  # Verify backup file exists and is recent
  ls -lh /var/backups/ifscms_*.sql
  ```

- [ ] Database connection pooling optimized
  ```python
  # Check database.py for pool_size and max_overflow settings
  ```

- [ ] Logging level set to INFO (not DEBUG)
  ```bash
  # Verify in logging_config.py: logging.INFO (not logging.DEBUG)
  ```

- [ ] Error handling doesn't expose sensitive information
  ```bash
  # Test 500 error response - should not contain traceback/internals
  ```

- [ ] CORS properly restricted
  ```bash
  # Only specified origins should be allowed
  # Test with disallowed origin - should get CORS error
  ```

- [ ] Admin credentials changed from defaults
  ```bash
  # Verify admin user has strong password (not 'admin123')
  ```

- [ ] Monitoring alerts configured
  - [ ] Error rate threshold (e.g., > 5% in 5 minutes)
  - [ ] Response time threshold (e.g., > 2000ms)
  - [ ] Disk space threshold (e.g., < 10% remaining)
  - [ ] Database connection pool threshold

- [ ] Log rotation and cleanup working
  ```bash
  # Verify old logs are being deleted
  find logs/ -type f -mtime +30 | wc -l  # Should be 0 or minimal
  ```

- [ ] Application restart handling
  ```bash
  # Verify app starts cleanly after database restart
  systemctl stop ifscms
  systemctl start ifscms
  curl http://localhost:8000/api/v1/health
  ```

---

## Deployment Procedures

### Development Deployment
1. Activate virtual environment
2. Install dependencies: `pip install -r requirements.txt`
3. Create/update `.env` file with development values
4. Run app: `uvicorn main:app --reload`
5. Access at `http://localhost:8000`
6. Check docs at `http://localhost:8000/docs`

### Staging Deployment
1. Create new `.env` file with staging values
2. Ensure database backup exists
3. Run migrations (if any): `python -m alembic upgrade head`
4. Install dependencies: `pip install -r requirements.txt`
5. Run tests: `pytest`
6. Start app: `uvicorn main:app --host 0.0.0.0 --port 8000`
7. Run health check: `curl http://localhost:8000/api/v1/health`
8. Monitor logs for errors: `tail -f logs/app.log`

### Production Deployment
1. Create new `.env` file with production values
2. Backup current database: `pg_dump > backup_$(date +%Y%m%d_%H%M%S).sql`
3. Run migrations (if any): `python -m alembic upgrade head`
4. Install dependencies: `pip install -r requirements.txt --no-dev`
5. Run tests: `pytest`
6. Start app with gunicorn: `gunicorn main:app -w 4 -b 0.0.0.0:8000`
7. Configure reverse proxy (nginx/Apache) to forward requests
8. Configure SSL/TLS certificate
9. Set up log rotation: `logrotate /etc/logrotate.d/ifscms`
10. Configure monitoring and alerting
11. Set up database backups and recovery procedure
12. Document any custom configurations

---

## Rollback Procedure

If deployment fails:

1. **Identify the issue**
   ```bash
   tail -f logs/errors.log
   ```

2. **Stop the application**
   ```bash
   # For manual deployment
   Ctrl+C
   
   # For systemd
   systemctl stop ifscms
   ```

3. **Restore from backup**
   ```bash
   # Restore database
   psql -U postgres ifscms < backup_YYYYMMDD_HHMMSS.sql
   
   # Or for SQLite
   cp backup_database.db ifscms.db
   ```

4. **Restore previous code version**
   ```bash
   git checkout previous_commit_hash
   # Or restore from backup deployment
   ```

5. **Restart application**
   ```bash
   uvicorn main:app --host 0.0.0.0 --port 8000
   # Or systemctl start ifscms
   ```

6. **Verify health**
   ```bash
   curl http://localhost:8000/api/v1/health
   ```

7. **Investigate root cause**
   - Check logs for errors
   - Review recent code changes
   - Check database integrity
   - Review environment configuration

---

## Post-Deployment Verification

### Immediate Checks (within 5 minutes)
- [ ] Application is running
  ```bash
  curl http://localhost:8000/api/v1/health
  ```

- [ ] Database is accessible
  ```bash
  curl http://localhost:8000/api/v1/clients \
    -H "Authorization: Bearer $TOKEN"
  ```

- [ ] Logs show no errors
  ```bash
  grep ERROR logs/app.log | tail -20
  ```

### Short-term Checks (within 1 hour)
- [ ] All critical endpoints responding
  ```bash
  # Test auth, clients, engagements, time entries
  ```

- [ ] Performance within acceptable range
  ```bash
  # Check logs/performance.log for response times
  grep "response_time" logs/performance.log | head -10
  ```

- [ ] No unusual error rates
  ```bash
  # Check logs/errors.log for spike in errors
  wc -l logs/errors.log
  ```

### Daily Checks (first day post-deployment)
- [ ] All endpoints tested with real data
- [ ] User workflows tested end-to-end
- [ ] Performance metrics reviewed
- [ ] Error logs reviewed and investigated
- [ ] Database integrity verified

### Weekly Checks (first week post-deployment)
- [ ] Log rotation working
  ```bash
  ls -la logs/
  ```

- [ ] Backups running successfully
  ```bash
  ls -lh /var/backups/ifscms_*.sql
  ```

- [ ] No memory leaks
  ```bash
  # Monitor memory usage over time
  ```

- [ ] All scheduled tasks running
  ```bash
  # Verify log cleanup, backups, monitoring
  ```

---

## Common Issues & Solutions

### Issue: Database connection failed
**Symptoms**: `Error: could not connect to server`
**Solution**:
1. Verify DATABASE_URL in `.env`
2. Check database service is running
3. Verify credentials are correct
4. Check network connectivity
5. Review database logs

### Issue: Port already in use
**Symptoms**: `Error: Address already in use`
**Solution**:
```bash
# Find process using port 8000
lsof -i :8000  # Linux/Mac
netstat -ano | findstr :8000  # Windows

# Kill the process
kill -9 <PID>  # Linux/Mac
taskkill /PID <PID> /F  # Windows

# Or use different port
uvicorn main:app --port 8001
```

### Issue: Permission denied on logs directory
**Symptoms**: `Permission denied: 'logs'`
**Solution**:
```bash
# Fix permissions
chmod 755 logs
chmod 644 logs/*
```

### Issue: SSL certificate error
**Symptoms**: `SSL: CERTIFICATE_VERIFY_FAILED`
**Solution**:
1. Verify certificate path in configuration
2. Ensure certificate is not expired
3. Verify certificate chain is complete
4. Check certificate permissions

### Issue: Rate limiting too aggressive
**Symptoms**: `429 Too Many Requests` on legitimate requests
**Solution**:
1. Review rate limit settings in `rate_limiting.py`
2. Increase limits if necessary
3. Configure IP whitelist for internal services
4. Check if requests are being batched correctly

### Issue: Log files growing too large
**Symptoms**: Disk space errors, slow logging
**Solution**:
1. Verify log rotation is enabled (10 MB max)
2. Reduce log level if too verbose
3. Implement log cleanup (>30 days auto-delete)
4. Monitor disk space

---

## Monitoring & Maintenance

### Daily Tasks
- [ ] Check application is running
- [ ] Review error logs for issues
- [ ] Verify performance metrics
- [ ] Check disk space usage

### Weekly Tasks
- [ ] Review user activity logs
- [ ] Verify backups are running
- [ ] Check for security vulnerabilities
- [ ] Update dependencies if critical patches available

### Monthly Tasks
- [ ] Full security audit
- [ ] Database optimization
- [ ] Capacity planning
- [ ] Update monitoring thresholds
- [ ] Review and archive old logs

### Quarterly Tasks
- [ ] Load testing
- [ ] Disaster recovery drill
- [ ] Security vulnerability scan
- [ ] Performance optimization review

---

## Success Criteria

Deployment is successful when:
1. All endpoints are responding with correct status codes
2. All tests pass (100% pass rate)
3. No errors in logs (error log is empty or contains only expected errors)
4. Performance metrics are within acceptable range (< 500ms avg response time)
5. Rate limiting is working correctly
6. Authentication and authorization working
7. Database is accessible and performing well
8. Logs are rotating correctly
9. Monitoring alerts are configured and working
10. Documentation is current and accurate
