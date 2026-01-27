#!/usr/bin/env python3
modules_to_test = [
    'auth', 'clients', 'audit', 'tax', 'accounting', 'advisory', 'time_billing',
    'firm_finance', 'capacity', 'grc', 'docs', 'hr', 'crm', 'reporting', 'integration', 'admin'
]

for mod in modules_to_test:
    try:
        exec(f'import {mod}')
        print(f'✓ {mod}')
    except Exception as e:
        print(f'✗ {mod}: {e}')
        import traceback
        traceback.print_exc()
        break
