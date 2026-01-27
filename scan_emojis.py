#!/usr/bin/env python
"""Scan all Python files for emoji characters"""

import os
import re

# Pattern to detect emoji-like characters
emoji_pattern = r'[\U0001F300-\U0001F9FF]|[\u2600-\u27BF]|[✓✗✅❌⚠️🔥📊📈]'

files_with_emojis = []

for root, dirs, files in os.walk('.'):
    # Skip common directories
    dirs[:] = [d for d in dirs if d not in ['.git', '__pycache__', '.pytest_cache']]
    
    for file in files:
        if file.endswith('.py'):
            filepath = os.path.join(root, file)
            try:
                with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    if re.search(emoji_pattern, content):
                        # Count lines and show context
                        lines = content.split('\n')
                        emoji_lines = []
                        for i, line in enumerate(lines, 1):
                            if re.search(emoji_pattern, line):
                                emoji_lines.append((i, line.strip()))
                        
                        if emoji_lines:
                            files_with_emojis.append({
                                'file': filepath,
                                'emoji_count': len(emoji_lines),
                                'lines': emoji_lines
                            })
            except Exception as e:
                pass

# Print results
if files_with_emojis:
    print('[EMOJI SCAN RESULTS]')
    print('=' * 70)
    print('Found emojis in {} file(s)'.format(len(files_with_emojis)))
    print('=' * 70)
    for item in files_with_emojis:
        file_path = item['file']
        emoji_count = item['emoji_count']
        print('\nFile: {}'.format(file_path))
        print('Emoji occurrences: {}'.format(emoji_count))
        print('Lines with emojis:')
        for line_num, line_text in item['lines'][:5]:  # Show first 5
            display_text = line_text[:70] if len(line_text) > 70 else line_text
            print('  Line {}: {}'.format(line_num, display_text))
else:
    print('[OK] No emoji characters found in any .py files')
