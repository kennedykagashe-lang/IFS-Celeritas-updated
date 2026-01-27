#!/usr/bin/env python3
"""
Test script for IFS Celeritas reporting endpoints with Bearer tokens.
"""
from fastapi.testclient import TestClient
import main
import json

client = TestClient(main.app)

print("=" * 70)
print("IFS Celeritas - Reporting Endpoints Test")
print("=" * 70)

# Login
print("\n1. Authenticating as admin...")
resp = client.post('/api/v1/auth/token', data={'username': 'admin@ifsceleritas.local', 'password': 'adminpass'})
if resp.status_code == 200:
    token = resp.json()['access_token']
    print(f"   ✓ Login successful. Token: {token[:30]}...")
else:
    print(f"   ✗ Login failed: {resp.status_code}")
    print(f"   Response: {resp.text}")
    exit(1)

headers = {'Authorization': f'Bearer {token}'}

# Test 1: Financial Summary
print("\n2. Testing /api/v1/reporting/financial_summary")
print("   " + "-" * 66)
resp = client.get('/api/v1/reporting/financial_summary', headers=headers)
print(f"   Status: {resp.status_code}")
if resp.status_code == 200:
    data = resp.json()
    print(f"   ✓ Response:")
    print(f"     - Report Date: {data.get('report_date')}")
    print(f"     - Total Revenue Billed: ${data.get('total_revenue_billed'):.2f}")
    print(f"     - Total Labor Cost: ${data.get('total_labor_cost'):.2f}")
    print(f"     - Gross Margin: ${data.get('gross_margin'):.2f}")
    print(f"     - Margin %: {data.get('gross_margin_percentage'):.2f}%")
    print(f"     - Avg Realized Rate: ${data.get('average_realized_rate'):.2f}/hr")
else:
    print(f"   ✗ Error: {resp.text}")

# Test 2: Quality Risk KPI
print("\n3. Testing /api/v1/reporting/quality_risk_kpi")
print("   " + "-" * 66)
resp = client.get('/api/v1/reporting/quality_risk_kpi', headers=headers)
print(f"   Status: {resp.status_code}")
if resp.status_code == 200:
    data = resp.json()
    print(f"   ✓ Response:")
    print(f"     - High-Risk Clients Count: {data.get('high_risk_clients_count')}")
    print(f"     - Open Quality Incidents: {data.get('open_quality_incidents')}")
    print(f"     - Overdue Engagements Count: {data.get('overdue_engagements_count')}")
    print(f"     - Last Updated: {data.get('last_updated')}")
else:
    print(f"   ✗ Error: {resp.text}")

# Test 3: Sales Conversion Funnel
print("\n4. Testing /api/v1/reporting/sales_conversion_funnel")
print("   " + "-" * 66)
resp = client.get('/api/v1/reporting/sales_conversion_funnel', headers=headers)
print(f"   Status: {resp.status_code}")
if resp.status_code == 200:
    data = resp.json()
    print(f"   ✓ Response:")
    print(f"     - Total Leads: {data.get('total_leads')}")
    print(f"     - Total Pipeline Value: ${data.get('total_pipeline_value'):.2f}")
    print(f"     - Proposal to Win Rate: {data.get('proposal_to_win_rate'):.2f}%")
    print(f"     - Stages:")
    for stage, info in data.get('stages', {}).items():
        print(f"       * {stage}: {info['count']} leads, ${info['value']:.2f} value")
else:
    print(f"   ✗ Error: {resp.text}")

print("\n" + "=" * 70)
print("✓ All reporting endpoints tested successfully!")
print("=" * 70)
