# Simple Bolt Integration Test
"""
Tests the Bolt integration endpoints
Company: https://business.bolt.eu/company/316195
"""

import requests
from datetime import date, timedelta

BASE_URL = "http://127.0.0.1:8000/api/v1"

print("=" * 70)
print("BOLT INTEGRATION TEST - Company ID: 316195")
print("Account: kenedy.kagashe@ifs.co.tz")
print("=" * 70)

# Login
print("\n1. Logging in...")
login = requests.post(
    f"{BASE_URL}/auth/token",
    data={"username": "admin@ifsceleritas.local", "password": "adminpass"}
)

if login.status_code != 200:
    print(f"X Login failed: {login.status_code}")
    print(login.text)
    exit(1)

token = login.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}
print("+ Logged in successfully")

# Test 1.5: Get Bolt connection info
print("\n1.5. Getting Bolt connection information...")
resp = requests.get(f"{BASE_URL}/field-visits/bolt/connection-info", headers=headers)
print(f"   Status: {resp.status_code}")
if resp.status_code == 200:
    data = resp.json()
    print(f"   + Bolt Username: {data['bolt_account']['username']}")
    print(f"   + Rides URL: {data['bolt_urls']['rides']}")
    print(f"   + Staff URL: {data['bolt_urls']['staff']}")
    print(f"   + Admin URL: {data['bolt_urls']['administrators']}")
else:
    print(f"   X Error: {resp.text}")

# Test 1.6: Get full dashboard access (Admin only)
print("\n1.6. Getting Bolt dashboard access credentials...")
resp = requests.get(f"{BASE_URL}/field-visits/bolt/dashboard-access", headers=headers)
print(f"   Status: {resp.status_code}")
if resp.status_code == 200:
    data = resp.json()
    print(f"   + Login URL: {data['login_url']}")
    print(f"   + Username: {data['credentials']['username']}")
    print(f"   + Password: {'*' * len(data['credentials']['password'])}")
    print(f"   + Dashboard sections: {len(data['dashboard_sections'])}")
else:
    print(f"   X Error: {resp.text}")

# Test 1: Staff Directory
print("\n2. Getting staff directory...")
resp = requests.get(f"{BASE_URL}/field-visits/bolt/staff-directory", headers=headers)
print(f"   Status: {resp.status_code}")
if resp.status_code == 200:
    data = resp.json()
    print(f"   + Company ID: {data.get('bolt_company_id')}")
    print(f"   + Rides URL: {data.get('bolt_rides_url')}")
    print(f"   + Staff URL: {data.get('bolt_staff_url')}")
    print(f"   + Total staff: {data.get('staff_count')}")
else:
    print(f"   X Error: {resp.text}")

# Test 2: Sync Bolt Staff Profiles
print("\n3. Syncing staff profiles from Bolt...")
profiles = [
    {
        "name": "System Administrator",
        "email": "admin@ifsceleritas.local",
        "phone": "+255712345678",
        "bolt_user_id": "bolt_001"
    }
]
resp = requests.post(
    f"{BASE_URL}/field-visits/bolt/sync-staff-profiles",
    headers=headers,
    json=profiles
)
print(f"   Status: {resp.status_code}")
if resp.status_code == 200:
    data = resp.json()
    print(f"   + Updated: {data['summary']['updated']}")
    print(f"   + Skipped: {data['summary']['skipped']}")
else:
    print(f"   X Error: {resp.text}")

# Test 3: Import Bolt Rides
print("\n4. Importing Bolt rides...")
tomorrow = (date.today() + timedelta(days=1)).isoformat()
rides = [
    {
        "bolt_order_id": "BOLT-TEST-001",
        "ride_date": tomorrow,
        "pickup_location": "Office",
        "dropoff_location": "Client Site",
        "ride_cost": 25000.0,
        "ride_distance_km": 15.0,
        "ride_duration_minutes": 30,
        "engagement_code": "ENG-001"
    }
]
resp = requests.post(
    f"{BASE_URL}/field-visits/bolt/bulk-import",
    headers=headers,
    json=rides
)
print(f"   Status: {resp.status_code}")
if resp.status_code == 200:
    data = resp.json()
    print(f"   + Imported: {data['summary']['imported']}")
    print(f"   + Skipped: {data['summary']['skipped']}")
else:
    print(f"   X Error: {resp.text}")

# Test 4: View Bolt Rides
print("\n5. Viewing Bolt rides...")
resp = requests.get(
    f"{BASE_URL}/field-visits/bolt/rides?engagement_code=ENG-001",
    headers=headers
)
print(f"   Status: {resp.status_code}")
if resp.status_code == 200:
    data = resp.json()
    print(f"   + Total rides: {data.get('total_rides', 0)}")
    print(f"   + Total cost: {data.get('total_cost', 0)} TZS")
else:
    print(f"   X Error: {resp.text}")

print("\n" + "=" * 70)
print("TEST COMPLETED")
print("Bolt URLs:")
print("  Rides: https://business.bolt.eu/company/316195/rides/orders")
print("  Staff: https://business.bolt.eu/company/316195/people/users")
print("=" * 70)
