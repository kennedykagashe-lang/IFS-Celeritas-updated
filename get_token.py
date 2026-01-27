#!/usr/bin/env python3
"""Get authentication token from IFS Celeritas API"""
import requests
import json
import time
import sys

# Wait for server to start
print("Waiting for server to start...")
time.sleep(2)

url = 'http://127.0.0.1:8001/api/v1/auth/token'
data = {'username': 'admin@ifsceleritas.local', 'password': 'adminpass'}

try:
    response = requests.post(url, data=data, timeout=5)
    if response.status_code == 200:
        token_data = response.json()
        print('✓ Authentication successful!\n')
        print('═' * 70)
        print('Access Token:')
        print('═' * 70)
        print(token_data['access_token'])
        print('═' * 70)
        print()
        print(f'Token Type: {token_data["token_type"]}')
        print(f'Expires In: {token_data["expires_in"]} minutes')
        print()
        print('Use this token in the Authorization header:')
        print(f'Authorization: Bearer {token_data["access_token"][:30]}...')
    else:
        print(f'✗ Error: {response.status_code}')
        print(response.text)
except requests.exceptions.ConnectionError:
    print('✗ Could not connect to server at http://127.0.0.1:8001')
    print('Make sure the server is running with: uvicorn main:app --host 127.0.0.1 --port 8001')
except Exception as e:
    print(f'✗ Error: {e}')
    sys.exit(1)
