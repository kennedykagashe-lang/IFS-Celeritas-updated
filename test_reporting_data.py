#!/usr/bin/env python3
"""Test reporting endpoints and display response data"""
from fastapi.testclient import TestClient
import main
import json

client = TestClient(main.app)

print("=== TESTING REPORTING ENDPOINTS ===\n")

# Login
resp = client.post('/api/v1/auth/token', 
    data={'username': 'admin@ifsceleritas.local', 'password': 'adminpass'})
token = resp.json()['access_token']
headers = {'Authorization': f'Bearer {token}'}

# Test endpoints
endpoints = [
    ('/api/v1/reporting/financial_summary', 'Financial Summary'),
    ('/api/v1/reporting/quality_risk_kpi', 'Quality & Risk KPI'),
    ('/api/v1/reporting/sales_conversion_funnel', 'Sales Conversion Funnel')
]

for endpoint, name in endpoints:
    print(f"--- {name} ---")
    resp = client.get(endpoint, headers=headers)
    print(f"Status: {resp.status_code}")
    if resp.status_code == 200:
        data = resp.json()
        print(f"Response: {json.dumps(data, indent=2)}")
    else:
        print(f"Error: {resp.text}")
    print()
