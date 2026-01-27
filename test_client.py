#!/usr/bin/env python3
"""Test with TestClient and proper error handling"""
import sys
import traceback

try:
    print("Creating TestClient...")
    from fastapi.testclient import TestClient
    import main
    
    client = TestClient(main.app)
    print("✓ TestClient created successfully")
    
    # Count routes
    api_routes = [r for r in main.app.routes if hasattr(r, 'path') and 'api/v1' in str(r.path)]
    print(f"\nTotal API routes: {len(api_routes)}")
    
    reporting_routes = [r for r in main.app.routes if hasattr(r, 'path') and 'reporting' in r.path]
    print(f"Reporting routes: {len(reporting_routes)}")
    
    if len(reporting_routes) == 0:
        print("\n⚠️ Reporting routes not found. All routes:")
        for r in main.app.routes:
            if hasattr(r, 'path'):
                print(f"  {r.path}")
    else:
        print("✓ Reporting routes registered correctly!")
    
except Exception as e:
    print(f"✗ Error: {e}")
    traceback.print_exc()
    sys.exit(1)
