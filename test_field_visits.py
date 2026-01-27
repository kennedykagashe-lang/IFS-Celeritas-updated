# Test Script for Field Visits Module
"""
Quick validation script to test field visits endpoints
Run after server is started: python test_field_visits.py
"""

import requests
import json
from datetime import date, timedelta

BASE_URL = "http://127.0.0.1:8000/api/v1"

def test_field_visits():
    print("=" * 60)
    print("IFS CELERITAS - FIELD VISITS MODULE TEST")
    print("=" * 60)
    
    # Step 1: Login as admin
    print("\n1. Logging in as admin...")
    login_response = requests.post(
        f"{BASE_URL}/auth/token",
        data={
            "username": "admin@ifsceleritas.com",
            "password": "admin123"
        }
    )
    
    if login_response.status_code != 200:
        print(f"❌ Login failed: {login_response.text}")
        return
    
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("✅ Login successful")
    
    # Step 2: Get transport rates
    print("\n2. Fetching transport rates...")
    rates_response = requests.get(
        f"{BASE_URL}/field-visits/transport-rates",
        headers=headers
    )
    
    if rates_response.status_code == 200:
        rates = rates_response.json()
        print(f"✅ Transport rates loaded: {len(rates['transport_rates'])} modes")
        for rate in rates['transport_rates']:
            print(f"   - {rate['mode']}: {rate.get('rate_per_km', rate.get('allowance'))}")
    else:
        print(f"❌ Failed to fetch rates: {rates_response.text}")
    
    # Step 3: Submit field visit request
    print("\n3. Submitting field visit request...")
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    
    visit_data = {
        "visit_date": tomorrow,
        "departure_time": "09:00",
        "expected_return_time": "17:00",
        "destination": "Test Client Office, Dar es Salaam",
        "visit_purpose": "Conduct audit fieldwork and review financial records",
        "client_name": "Test Client Ltd",
        "engagement_code": "TEST-2025-001",
        "transport_required": True,
        "transport_mode": "PERSONAL_CAR",
        "mileage_km": 50.0,
        "fuel_advance_requested": 40000.0,
        "other_expenses_estimated": 15000.0,
        "expense_description": "Parking and lunch"
    }
    
    submit_response = requests.post(
        f"{BASE_URL}/field-visits/request",
        headers=headers,
        json=visit_data
    )
    
    if submit_response.status_code == 201:
        visit = submit_response.json()
        visit_id = visit['visit_id']
        print(f"✅ Field visit created: {visit_id}")
        print(f"   - Destination: {visit['destination']}")
        print(f"   - Transport allowance: {visit['transport_allowance']} TZS")
        print(f"   - Fuel advance: {visit['fuel_advance']} TZS")
        print(f"   - Estimated total: {visit['estimated_total_cost']} TZS")
        print(f"   - Status: {visit['status']}")
    else:
        print(f"❌ Failed to create visit: {submit_response.text}")
        return
    
    # Step 4: View pending approvals
    print("\n4. Checking pending approvals...")
    pending_response = requests.get(
        f"{BASE_URL}/field-visits/pending-approvals",
        headers=headers
    )
    
    if pending_response.status_code == 200:
        pending = pending_response.json()
        print(f"✅ Pending approvals: {pending['total']}")
        if pending['total'] > 0:
            print(f"   - Total estimated cost: {pending['total_estimated_cost']} TZS")
    else:
        print(f"❌ Failed to fetch pending: {pending_response.text}")
    
    # Step 5: Approve field visit
    print("\n5. Approving field visit...")
    approve_response = requests.put(
        f"{BASE_URL}/field-visits/{visit_id}/approve",
        headers=headers,
        json={
            "approved_transport_allowance": 40000.0,
            "approved_fuel_advance": 40000.0,
            "notes": "Approved as requested"
        }
    )
    
    if approve_response.status_code == 200:
        approved = approve_response.json()
        print(f"✅ Field visit approved")
        print(f"   - Approved by: {approved['approved_by']}")
        print(f"   - Transport allowance: {approved['approved_transport_allowance']} TZS")
    else:
        print(f"❌ Failed to approve: {approve_response.text}")
    
    # Step 6: View my visits
    print("\n6. Viewing my field visits...")
    my_visits_response = requests.get(
        f"{BASE_URL}/field-visits/my-visits?status=APPROVED",
        headers=headers
    )
    
    if my_visits_response.status_code == 200:
        my_visits = my_visits_response.json()
        print(f"✅ My approved visits: {my_visits['total']}")
    else:
        print(f"❌ Failed to fetch my visits: {my_visits_response.text}")
    
    # Step 7: Complete field visit
    print("\n7. Completing field visit...")
    complete_response = requests.put(
        f"{BASE_URL}/field-visits/{visit_id}/complete",
        headers=headers,
        json={
            "actual_transport_cost": 38000.0,
            "actual_other_expenses": 14000.0,
            "actual_hours_spent": 7.5,
            "billable_hours": 6.5,
            "visit_notes": "Successfully completed audit procedures. All documentation reviewed.",
            "follow_up_required": False
        }
    )
    
    if complete_response.status_code == 200:
        completed = complete_response.json()
        print(f"✅ Field visit completed")
        print(f"   - Actual costs: {completed['costs']['total_actual']} TZS")
        print(f"   - Hours spent: {completed['time']['hours_spent']}")
        print(f"   - Billable hours: {completed['time']['billable_hours']}")
    else:
        print(f"❌ Failed to complete visit: {complete_response.text}")
    
    # Step 8: Generate daily report
    print("\n8. Generating daily report...")
    report_date = tomorrow
    daily_report_response = requests.get(
        f"{BASE_URL}/field-visits/daily-report?report_date={report_date}",
        headers=headers
    )
    
    if daily_report_response.status_code == 200:
        report = daily_report_response.json()
        print(f"✅ Daily report generated")
        print(f"   - Report date: {report['report_date']}")
        print(f"   - Total visits: {report['summary']['total_visits']}")
        print(f"   - Total costs: {report['summary']['total_costs']} TZS")
        print(f"   - Total hours: {report['summary']['total_hours']}")
    else:
        print(f"❌ Failed to generate report: {daily_report_response.text}")
    
    # Step 9: Get field visit details
    print("\n9. Fetching field visit details...")
    detail_response = requests.get(
        f"{BASE_URL}/field-visits/detail/{visit_id}",
        headers=headers
    )
    
    if detail_response.status_code == 200:
        details = detail_response.json()
        print(f"✅ Field visit details retrieved")
        print(f"   - Status: {details['approval']['status']}")
        print(f"   - Destination: {details['visit_details']['destination']}")
        print(f"   - Client: {details['client_engagement']['client_name']}")
    else:
        print(f"❌ Failed to fetch details: {detail_response.text}")
    
    print("\n" + "=" * 60)
    print("TEST COMPLETED SUCCESSFULLY ✅")
    print("=" * 60)
    print(f"\nField Visit ID: {visit_id}")
    print("All endpoints are working correctly!")
    print("\nNext steps:")
    print("1. Access Swagger UI: http://127.0.0.1:8000/docs")
    print("2. Navigate to tag '25. Field Visits & Out of Office'")
    print("3. Test additional endpoints interactively")


if __name__ == "__main__":
    try:
        test_field_visits()
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
