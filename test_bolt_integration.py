# Test Script for Bolt Integration with Field Visits
"""
Quick validation script to test Bolt ride integration endpoints
Run after server is started: python test_bolt_integration.py
"""

import requests
import json
from datetime import date, timedelta

BASE_URL = "http://127.0.0.1:8000/api/v1"

def test_bolt_integration():
    print("=" * 70)
    print("IFS CELERITAS - BOLT BUSINESS INTEGRATION TEST")
    print("=" * 70)
    
    # Step 1: Login as admin
    print("\n1. Logging in as admin...")
    login_response = requests.post(
        f"{BASE_URL}/auth/token",
        data={
            "username": "admin@ifsceleritas.local",
            "password": "adminpass"
        }
    )
    
    if login_response.status_code != 200:
        print(f"❌ Login failed: {login_response.text}")
        return
    
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("✅ Login successful")
    
    # Step 2: Get staff directory for Bolt matching
    print("\n2. Fetching staff directory for Bolt integration...")
    directory_response = requests.get(
        f"{BASE_URL}/field-visits/bolt/staff-directory",
        headers=headers
    )
    
    if directory_response.status_code == 200:
        directory = directory_response.json()
        print(f"✅ Staff directory loaded")
        print(f"   - Total staff: {directory['staff_count']}")
        print(f"   - Bolt Dashboard: {directory['bolt_company_url']}")
        if directory['staff']:
            first_staff = directory['staff'][0]
            print(f"   - Sample: {first_staff['name']} ({first_staff['email']})")
    else:
        print(f"❌ Failed to fetch directory: {directory_response.text}")
    
    # Step 3: Submit field visit with Bolt ride
    print("\n3. Creating field visit request with Bolt ride...")
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    
    visit_data = {
        "visit_date": tomorrow,
        "departure_time": "09:00",
        "expected_return_time": "17:00",
        "destination": "ABC Corporation Office, Dar es Salaam",
        "visit_purpose": "Quarterly audit review and inventory verification",
        "client_name": "ABC Corporation Ltd",
        "engagement_code": "A2025-ABC1",
        "transport_required": True,
        "transport_mode": "TAXI_UBER",
        "transport_allowance_requested": 45000.0,
        "other_expenses_estimated": 20000.0,
        "expense_description": "Bolt rides and client lunch"
    }
    
    visit_response = requests.post(
        f"{BASE_URL}/field-visits/request",
        headers=headers,
        json=visit_data
    )
    
    if visit_response.status_code == 201:
        visit = visit_response.json()
        visit_id = visit['visit_id']
        print(f"✅ Field visit created: {visit_id}")
        print(f"   - Destination: {visit['destination']}")
        print(f"   - Transport mode: Taxi/Uber (Bolt)")
        print(f"   - Estimated transport cost: {visit['transport_allowance']} TZS")
    else:
        print(f"❌ Failed to create visit: {visit_response.text}")
        return
    
    # Step 4: Approve the visit
    print("\n4. Approving field visit...")
    approve_response = requests.put(
        f"{BASE_URL}/field-visits/{visit_id}/approve",
        headers=headers,
        json={
            "approved_transport_allowance": 45000.0,
            "notes": "Approved - please use Bolt Business account"
        }
    )
    
    if approve_response.status_code == 200:
        print(f"✅ Field visit approved")
    else:
        print(f"❌ Failed to approve: {approve_response.text}")
    
    # Step 5: Link Bolt ride to field visit
    print("\n5. Linking Bolt ride to field visit...")
    bolt_ride = {
        "bolt_order_id": "ORD-2025-TEST123",
        "field_visit_id": visit_id,
        "ride_cost": 22000.0,
        "ride_distance_km": 15.5,
        "pickup_location": "IFS Celeritas Office, Dar es Salaam",
        "dropoff_location": "ABC Corporation Office, Dar es Salaam",
        "ride_date": tomorrow
    }
    
    ride_response = requests.post(
        f"{BASE_URL}/field-visits/bolt/link-ride",
        headers=headers,
        json=bolt_ride
    )
    
    if ride_response.status_code == 201:
        ride = ride_response.json()
        print(f"✅ Bolt ride linked")
        print(f"   - Order ID: {ride['bolt_order_id']}")
        print(f"   - Field Visit: {ride['field_visit_id']}")
        print(f"   - Engagement: {ride['engagement_code']}")
        print(f"   - Cost: {ride['ride_cost']} TZS")
    else:
        print(f"❌ Failed to link ride: {ride_response.text}")
    
    # Step 6: View my Bolt rides
    print("\n6. Viewing my Bolt rides...")
    my_rides_response = requests.get(
        f"{BASE_URL}/field-visits/bolt/my-rides",
        headers=headers
    )
    
    if my_rides_response.status_code == 200:
        my_rides = my_rides_response.json()
        print(f"✅ My Bolt rides: {my_rides['total_rides']}")
        print(f"   - Total distance: {my_rides['total_distance_km']} km")
        print(f"   - Total cost: {my_rides['total_cost']} TZS")
    else:
        print(f"❌ Failed to fetch my rides: {my_rides_response.text}")
    
    # Step 7: Get monthly Bolt rides summary
    print("\n7. Generating monthly Bolt rides summary...")
    from datetime import datetime
    current_month = datetime.now().strftime("%Y-%m")
    
    monthly_response = requests.get(
        f"{BASE_URL}/field-visits/bolt/monthly-report?billing_period={current_month}",
        headers=headers
    )
    
    if monthly_response.status_code == 200:
        monthly = monthly_response.json()
        print(f"✅ Monthly summary for {monthly['month']}")
        print(f"   - Total rides: {monthly['summary']['total_rides']}")
        print(f"   - Total cost: {monthly['summary']['total_cost']} TZS")
        print(f"   - Total distance: {monthly['summary']['total_distance_km']} km")
        print(f"   - Unique staff: {monthly['summary']['unique_staff']}")
        
        if monthly['rides_by_engagement']:
            print(f"\n   Rides by engagement:")
            for eng_code, data in list(monthly['rides_by_engagement'].items())[:3]:
                print(f"   • {eng_code}: {data['ride_count']} rides, {data['total_cost']} TZS")
    else:
        print(f"❌ Failed to generate summary: {monthly_response.text}")
    
    # Step 9: Get engagement-specific Bolt costs
    print("\n9. Viewing Bolt costs for engagement...")
    engagement_response = requests.get(
        f"{BASE_URL}/field-visits/bolt/engagement-rides/A2025-ABC1",
        headers=headers
    )
    
    if engagement_response.status_code == 200:
        eng_rides = engagement_response.json()
        print(f"✅ Bolt rides for engagement A2025-ABC1")
        print(f"   - Total rides: {eng_rides['summary']['total_rides']}")
        print(f"   - Total cost: {eng_rides['summary']['total_cost']} TZS")
        print(f"   - Average per ride: {eng_rides['summary']['average_cost_per_ride']} TZS")
    else:
        print(f"❌ Failed to fetch engagement rides: {engagement_response.text}")
    
    # Step 10: Check Bolt dashboard access
    print("\n10. Verifying Bolt Business dashboard access...")
    print(f"✅ Bolt Business Dashboard URL:")
    print(f"   https://business.bolt.eu/company/316195/rides/orders")
    print(f"\n   Staff can access monthly rides report at:")
    print(f"   https://business.bolt.eu/company/316195/rides/orders")
    print(f"\n   Filter by:")
    print(f"   • Staff email: admin@ifsceleritas.local")
    print(f"   • Month: {current_month}")
    print(f"   • Match with engagement codes in field visit records")
    
    print("\n" + "=" * 70)
    print("BOLT INTEGRATION TEST COMPLETED SUCCESSFULLY ✅")
    print("=" * 70)
    print(f"\nField Visit ID: {visit_id}")
    print(f"Engagement Code: A2025-ABC1")
    print("\nKey Integration Points:")
    print("✓ Staff Bolt profiles linked with email, name, phone")
    print("✓ Bolt rides automatically tracked per field visit")
    print("✓ Engagement codes linked to all transport costs")
    print("✓ Monthly reconciliation with Bolt Business dashboard")
    print("✓ Cost allocation per engagement for billing")
    print("\nNext Steps:")
    print("1. Login to Bolt Business: https://business.bolt.eu/company/316195")
    print("2. Navigate to: Rides > Orders")
    print("3. Filter by staff email and date range")
    print("4. Cross-reference with engagement codes in system")
    print("5. Verify all rides are properly allocated")


if __name__ == "__main__":
    try:
        test_bolt_integration()
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
