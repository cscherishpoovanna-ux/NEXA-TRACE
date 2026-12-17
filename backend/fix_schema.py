import sqlite3
import os

db_path = 'instance/nexa_trace.db'
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Get the current column info
cursor.execute('PRAGMA table_info(auth_users)')
cols = cursor.fetchall()
print('Current columns:')
for c in cols:
    print(c)

# Check if user_profile_id exists
col_names = [c[1] for c in cols]
if 'user_profile_id' in col_names:
    print('\nUser profile_id mismatch detected. Need to fix schema.')

# Get all data first
cursor.execute('''
    SELECT id, user_profile_id, password_hash, password_changed_at, failed_login_attempts,
           account_locked_until, last_login_at, last_login_ip, mfa_status, mfa_secret,
           current_session_id, csrf_token, created_at, updated_at
    FROM auth_users
''')
data = cursor.fetchall()
print(f'\nMigrating {len(data)} auth_users records...')

# Drop the old table
cursor.execute('DROP TABLE auth_users')

# Create with correct schema matching the model
cursor.execute('''CREATE TABLE auth_users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id INTEGER NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    password_changed_at DATETIME NOT NULL DEFAULT (datetime("now")),
    failed_login_attempts INTEGER DEFAULT 0,
    account_locked_until DATETIME,
    last_login_at DATETIME,
    last_login_ip VARCHAR(45),
    mfa_status VARCHAR(8) NOT NULL DEFAULT "disabled",
    mfa_secret VARCHAR(32),
    current_session_id VARCHAR(64),
    csrf_token VARCHAR(64),
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL,
    UNIQUE (profile_id)
)''')

# Recreate index
cursor.execute('CREATE INDEX ix_auth_users_session_id ON auth_users (current_session_id)')

# Insert data with correct column name
for row in data:
    cursor.execute('''INSERT INTO auth_users
        (id, profile_id, password_hash, password_changed_at, failed_login_attempts,
         account_locked_until, last_login_at, last_login_ip, mfa_status, mfa_secret,
         current_session_id, csrf_token, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''', row)

conn.commit()
conn.close()
print('Done! Schema fixed and data migrated.')