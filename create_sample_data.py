#!/usr/bin/env python3
"""Create sample data to demonstrate the reporting endpoints"""
from fastapi.testclient import TestClient
import main
import json
from datetime import datetime, timedelta

client = TestClient(main.app)

print("=" * 90)
print("CREATING SAMPLE DATA FOR REPORTING DEMO")
print("=" * 90)
print()

# Authenticate
auth_response = client.post('/api/v1/auth/token', 
    data={'username': 'admin@ifsceleritas.local', 'password': 'adminpass'})
token = auth_response.json()['access_token']
headers = {'Authorization': f'Bearer {token}'}

# Step 1: Create a client
print("Step 1: Creating a sample client...")
client_data = {
    "name": "Acme Corporation",
    "industry": "Manufacturing",
    "tax_id": "EIN123456789",
    "registration_number": "REG001",
    "risk_assessment_score": 2.5
}
client_response = client.post('/api/v1/clients/', json=client_data, headers=headers)
if client_response.status_code == 201:
    client_id = client_response.json()['id']
    print(f"✓ Client created with ID: {client_id}\n")
else:
    print(f"✗ Failed to create client: {client_response.text}\n")
    exit(1)

# Step 2: Create an audit engagement
print("Step 2: Creating an audit engagement...")
engagement_data = {
    "client_id": client_id,
    "service_type": "Audit",
    "status": "Planning",
    "start_date": datetime.now().isoformat(),
    "end_date": (datetime.now() + timedelta(days=60)).isoformat(),
    "partner_user_id": 1,
    "materiality_benchmark": "Total Assets",
    "risk_assessment_summary": "Low risk client with stable financials"
}
engagement_response = client.post('/api/v1/audit/engagements', json=engagement_data, headers=headers)
if engagement_response.status_code == 201:
    engagement = engagement_response.json()
    engagement_id = engagement['id']
    print(f"✓ Engagement created with ID: {engagement_id}\n")
else:
    print(f"✗ Failed to create engagement: {engagement_response.text}\n")
    exit(1)

# Step 3: Create time entries
print("Step 3: Creating time entries...")
time_entries = [
    {"engagement_id": engagement_id, "user_id": 1, "hours": 8.0, "work_date": datetime.now().isoformat(), "description": "Risk assessment and planning"},
    {"engagement_id": engagement_id, "user_id": 1, "hours": 6.0, "work_date": (datetime.now() - timedelta(days=1)).isoformat(), "description": "Audit procedures review"},
    {"engagement_id": engagement_id, "user_id": 1, "hours": 7.5, "work_date": (datetime.now() - timedelta(days=2)).isoformat(), "description": "Testing and documentation"},
]

for entry in time_entries:
    time_response = client.post('/api/v1/time/entries', json=entry, headers=headers)
    if time_response.status_code == 201:
        print(f"  ✓ Time entry created: {entry['hours']} hours on {entry['description']}")
    else:
        print(f"  ✗ Failed: {time_response.text}")
print()

# Step 4: Create an invoice
print("Step 4: Creating an invoice...")
invoice_data = {
    "engagement_id": engagement_id,
    "total_billed_amount": 5000.00,
    "status": "Sent"
}
invoice_response = client.post('/api/v1/finance/invoices', json=invoice_data, headers=headers)
if invoice_response.status_code == 201:
    print(f"✓ Invoice created for ${invoice_data['total_billed_amount']}\n")
else:
    print(f"✗ Failed to create invoice: {invoice_response.text}\n")

# Step 5: Create leads for sales funnel
print("Step 5: Creating leads for sales pipeline...")
leads = [
    {"client_id": client_id, "current_stage": "Prospect", "estimated_fee": 15000},
    {"client_id": client_id, "current_stage": "Proposal", "estimated_fee": 12000},
    {"client_id": client_id, "current_stage": "Negotiation", "estimated_fee": 10000},
]

for lead in leads:
    lead_response = client.post('/api/v1/crm/leads', json=lead, headers=headers)
    if lead_response.status_code == 201:
        print(f"  ✓ Lead created: {lead['current_stage']} - ${lead['estimated_fee']}")
    else:
        print(f"  ✗ Failed: {lead_response.text}")
print()

# Step 6: Test reporting endpoints with data
print("=" * 90)
print("TESTING REPORTING ENDPOINTS WITH DATA")
print("=" * 90)
print()

endpoints = [
    ('/api/v1/reporting/financial_summary', 'Financial Summary'),
    ('/api/v1/reporting/quality_risk_kpi', 'Quality & Risk KPI'),
    ('/api/v1/reporting/sales_conversion_funnel', 'Sales Conversion Funnel')
]

for endpoint, name in endpoints:
    print(f"--- {name} ---")
    response = client.get(endpoint, headers=headers)
    if response.status_code == 200:
        data = response.json()
        print(json.dumps(data, indent=2))
    else:
        print(f"Error: {response.text}")
    print()

print("=" * 90)
print("SAMPLE DATA CREATION COMPLETE!")
print("=" * 90)
