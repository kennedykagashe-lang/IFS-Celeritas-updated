#!/usr/bin/env python3
"""Get authentication token directly from the app"""
from fastapi.testclient import TestClient
import main

client = TestClient(main.app)

# Get token
response = client.post('/api/v1/auth/token', 
    data={'username': 'admin@ifsceleritas.local', 'password': 'adminpass'})

if response.status_code == 200:
    token_data = response.json()
    print('✓ Authentication successful!\n')
    print('═' * 80)
    print('ACCESS TOKEN:')
    print('═' * 80)
    print(token_data['access_token'])
    print('═' * 80)
    print()
    print(f'Token Type: {token_data["token_type"]}')
    print(f'Expires In: {token_data["expires_in"]} minutes')
    print()
    print('Use this token in the Authorization header:')
    print(f'Authorization: Bearer {token_data["access_token"][:40]}...')
    print()
    print('Example curl command:')
    print(f'curl -H "Authorization: Bearer {token_data["access_token"][:40]}..." \\')
    print('  http://127.0.0.1:8001/api/v1/reporting/financial_summary')
else:
    print(f'✗ Error: {response.status_code}')
    print(response.text)
