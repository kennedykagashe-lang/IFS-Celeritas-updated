#!/usr/bin/env python3
import main

# Check how many routes were included
api_routes = [r.path for r in main.app.routes if hasattr(r, 'path') and 'api/v1' in str(r.path)]
print(f"Total API routes: {len(api_routes)}")
print("\nAPI endpoints by prefix:")
prefixes = {}
for route in api_routes:
    parts = route.split('/')
    if len(parts) >= 3:
        prefix = parts[2]  # Get /auth, /clients, etc.
        if prefix not in prefixes:
            prefixes[prefix] = []
        prefixes[prefix].append(route)

for prefix in sorted(prefixes.keys()):
    print(f"  /{prefix}: {len(prefixes[prefix])} routes")

# Check specifically for reporting
reporting_routes = [r for r in main.app.routes if hasattr(r, 'path') and 'reporting' in r.path]
if not reporting_routes:
    print("\n⚠️  reporting routes NOT found in app!")
    print("\nDEBUG: All app routes:")
    for r in main.app.routes:
        if hasattr(r, 'path'):
            print(f"  {r.path}")
else:
    print(f"\n✓ reporting routes found: {len(reporting_routes)}")
    for r in reporting_routes:
        print(f"  {r.path}")
