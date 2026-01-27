#!/usr/bin/env python3
"""
Direct test of reporting endpoints - debug version.
"""
from fastapi.testclient import TestClient
import main
import json

client = TestClient(main.app)

print("\n=== Debug Test ===\n")

# First check if endpoints exist at all
print("1. Checking endpoint availability...")
resp = client.get('/api/v1/status')
print(f"   /api/v1/status: {resp.status_code} (sanity check)")

# Check auth endpoint
print("\n2. Testing authentication...")
resp = client.post('/api/v1/auth/token', data={'username': 'admin@ifsceleritas.local', 'password': 'adminpass'})
print(f"   POST /api/v1/auth/token: {resp.status_code}")
if resp.status_code != 200:
    print(f"   Response: {resp.text}")
    exit(1)

token_data = resp.json()
token = token_data.get('access_token')
print(f"   ✓ Got token: {token[:30]}...")

# Test with token
print("\n3. Testing reporting endpoints WITH Bearer token...")
headers = {'Authorization': f'Bearer {token}'}

# Try each endpoint
endpoints = [
    '/api/v1/reporting/financial_summary',
    '/api/v1/reporting/quality_risk_kpi',
    '/api/v1/reporting/sales_conversion_funnel'
]

for endpoint in endpoints:
    resp = client.get(endpoint, headers=headers)
    print(f"   {endpoint}: {resp.status_code}")
    if resp.status_code != 200:
        print(f"      Error: {resp.text}")

# Also try without token to see if that's the issue
print("\n4. Testing reporting endpoints WITHOUT Bearer token (expect 401)...")
for endpoint in endpoints:
    resp = client.get(endpoint)
    print(f"   {endpoint}: {resp.status_code}")

print("\n=== End Debug ===\n")
