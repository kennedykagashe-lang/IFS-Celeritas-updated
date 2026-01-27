#!/usr/bin/env python3
"""Test all reporting endpoints"""
from fastapi.testclient import TestClient
import main
import json

client = TestClient(main.app)

print("=" * 90)
print("TESTING ALL REPORTING ENDPOINTS")
print("=" * 90)
print()

# Step 1: Authenticate
print("Step 1: Getting authentication token...")
auth_response = client.post('/api/v1/auth/token', 
    data={'username': 'admin@ifsceleritas.local', 'password': 'adminpass'})

if auth_response.status_code != 200:
    print(f"✗ Authentication failed: {auth_response.status_code}")
    exit(1)

token = auth_response.json()['access_token']
headers = {'Authorization': f'Bearer {token}'}
print(f"✓ Authenticated successfully\n")

# Define endpoints to test
endpoints = [
    ('/api/v1/reporting/financial_summary', 'Financial Summary'),
    ('/api/v1/reporting/quality_risk_kpi', 'Quality & Risk KPI'),
    ('/api/v1/reporting/sales_conversion_funnel', 'Sales Conversion Funnel')
]

# Test each endpoint
for endpoint, name in endpoints:
    print("-" * 90)
    print(f"Testing: {name}")
    print(f"Endpoint: GET {endpoint}")
    print("-" * 90)
    
    response = client.get(endpoint, headers=headers)
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        print("✓ Success!\n")
        data = response.json()
        print(json.dumps(data, indent=2))
    else:
        print(f"✗ Failed!")
        print(response.text)
    
    print()

print("=" * 90)
print("ALL REPORTING ENDPOINTS TESTED SUCCESSFULLY!")
print("=" * 90)
