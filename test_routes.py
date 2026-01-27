#!/usr/bin/env python3
"""Debug script to list all registered routes and test reporting endpoints"""

from fastapi.testclient import TestClient
import main

# Print all registered routes
print("\n=== ALL REGISTERED ROUTES ===")
for route in main.app.routes:
    print(f"  {route.path} -> {route.methods if hasattr(route, 'methods') else 'N/A'}")

print("\n=== REPORTING ENDPOINT TESTS ===")
client = TestClient(main.app)

# Test with auth
print("\n1. Login to get token...")
resp = client.post('/api/v1/auth/token', 
    data={'username': 'admin@ifsceleritas.local', 'password': 'adminpass'})
print(f"   Status: {resp.status_code}")
if resp.status_code == 200:
    token = resp.json()['access_token']
    headers = {'Authorization': f'Bearer {token}'}
    print(f"   Token obtained: {token[:30]}...")
    
    # Test each reporting endpoint
    endpoints = [
        '/api/v1/reporting/financial_summary',
        '/api/v1/reporting/quality_risk_kpi',
        '/api/v1/reporting/sales_conversion_funnel'
    ]
    
    for endpoint in endpoints:
        print(f"\n2. Testing {endpoint}...")
        resp = client.get(endpoint, headers=headers)
        print(f"   Status: {resp.status_code}")
        if resp.status_code == 200:
            print(f"   ✓ Success")
        else:
            print(f"   ✗ Failed: {resp.text[:100]}")
else:
    print(f"   ✗ Login failed: {resp.text}")
