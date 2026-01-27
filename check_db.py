import sqlite3
import os

db_file = 'ifscms.db'

# Check if database exists
if os.path.exists(db_file):
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    
    # Check if table exists
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='time_entries'")
    table_exists = cursor.fetchone()
    
    if table_exists:
        # Get current columns
        cursor.execute('PRAGMA table_info(time_entries)')
        columns = cursor.fetchall()
        col_names = [col[1] for col in columns]
        
        print('[INFO] Current columns in time_entries:')
        for col in col_names:
            print(f'  - {col}')
        
        # Check if screen_time_session_id exists
        if 'screen_time_session_id' not in col_names:
            print('[INFO] Adding missing screen_time_session_id column...')
            cursor.execute('ALTER TABLE time_entries ADD COLUMN screen_time_session_id INTEGER')
            conn.commit()
            print('[OK] Column added')
        else:
            print('[OK] Column already exists')
    
    conn.close()
else:
    print('[INFO] Database file does not exist yet')
