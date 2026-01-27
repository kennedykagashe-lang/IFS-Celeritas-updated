#!/usr/bin/env python3
"""Test the financial summary reporting endpoint"""
from fastapi.testclient import TestClient
import main
import json

client = TestClient(main.app)

print("=" * 80)
print("TESTING FINANCIAL SUMMARY ENDPOINT")
print("=" * 80)
print()

# Step 1: Authenticate
print("Step 1: Getting authentication token...")
auth_response = client.post('/api/v1/auth/token', 
    data={'username': 'admin@ifsceleritas.local', 'password': 'adminpass'})

if auth_response.status_code != 200:
    print(f"✗ Authentication failed: {auth_response.status_code}")
    print(auth_response.text)
    exit(1)

token = auth_response.json()['access_token']
headers = {'Authorization': f'Bearer {token}'}
print(f"✓ Authenticated successfully")
print()

# Step 2: Call financial summary endpoint
print("Step 2: Calling /api/v1/reporting/financial_summary...")
response = client.get('/api/v1/reporting/financial_summary', headers=headers)

print(f"Status Code: {response.status_code}")
print()

if response.status_code == 200:
    print("✓ Request successful!")
    print()
    data = response.json()
    
    print("Response Data:")
    print("-" * 80)
    print(json.dumps(data, indent=2))
    print("-" * 80)
    print()
    
    print("Summary:")
    print(f"  Report Date: {data['report_date']}")
    print(f"  Total Revenue Billed: ${data['total_revenue_billed']:.2f}")
    print(f"  Total Labor Cost: ${data['total_labor_cost']:.2f}")
    print(f"  Gross Margin: ${data['gross_margin']:.2f}")
    print(f"  Gross Margin %: {data['gross_margin_percentage']:.2f}%")
    print(f"  Average Realized Rate: ${data['average_realized_rate']:.2f}")
    print()
    
    if data['total_revenue_billed'] == 0:
        print("ℹ️  No data yet - the database is empty. Create some clients, engagements,")
        print("    time entries, and invoices to see financial metrics.")
    
else:
    print(f"✗ Request failed with status {response.status_code}")
    print("Response:")
    print(response.text)
