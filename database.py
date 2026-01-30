import sqlite3
import datetime
import os

# Use a data directory if it exists (for Docker volume), otherwise use current directory
DATA_DIR = os.environ.get('DATA_DIR', '.')
DB_NAME = os.path.join(DATA_DIR, 'inventory.db')

def get_db():
    # Ensure the directory exists if it's not the current one
    if DATA_DIR != '.' and not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)
        
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    
    # Computers table
    c.execute('''
        CREATE TABLE IF NOT EXISTS computers (
            mac_address TEXT PRIMARY KEY,
            computer_name TEXT,
            user_name TEXT,
            user_account TEXT,
            ip_address TEXT,
            serial_number TEXT,
            model TEXT,
            brand TEXT,
            antivirus TEXT,
            location TEXT,
            last_seen TIMESTAMP,
            status TEXT,
            os_name TEXT,
            os_license TEXT,
            office_license TEXT
        )
    ''')
    
    # Check if columns exist (for migration)
    c.execute("PRAGMA table_info(computers)")
    columns = [column[1] for column in c.fetchall()]
    
    if 'os_name' not in columns:
        c.execute("ALTER TABLE computers ADD COLUMN os_name TEXT")
    if 'os_license' not in columns:
        c.execute("ALTER TABLE computers ADD COLUMN os_license TEXT")
    if 'office_license' not in columns:
        c.execute("ALTER TABLE computers ADD COLUMN office_license TEXT")

    # Software table
    c.execute('''
        CREATE TABLE IF NOT EXISTS software (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            computer_mac TEXT,
            name TEXT,
            version TEXT,
            install_date TEXT,
            FOREIGN KEY(computer_mac) REFERENCES computers(mac_address)
        )
    ''')
    conn.commit()
    conn.close()

def update_computer(data):
    conn = get_db()
    c = conn.cursor()
    
    now = datetime.datetime.now()
    
    c.execute('''
        INSERT OR REPLACE INTO computers (
            mac_address, computer_name, user_name, user_account, ip_address, 
            serial_number, model, brand, antivirus, location, last_seen, status,
            os_name, os_license, office_license
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        data['mac'], data['hostname'], data['username'], data['user_account'], data['ip'],
        data['serial'], data['model'], data['brand'], data['antivirus'], data.get('location', ''),
        now, 'online',
        data.get('os_name', 'Unknown'), data.get('os_license', 'Unknown'), data.get('office_license', 'Unknown')
    ))
    
    # Update software
    c.execute('DELETE FROM software WHERE computer_mac = ?', (data['mac'],))
    for prog in data.get('software', []):
        c.execute('''
            INSERT INTO software (computer_mac, name, version, install_date)
            VALUES (?, ?, ?, ?)
        ''', (data['mac'], prog['name'], prog['version'], prog['install_date']))
        
    conn.commit()
    conn.close()

def set_offline(mac):
    conn = get_db()
    c = conn.cursor()
    c.execute('UPDATE computers SET status = ? WHERE mac_address = ?', ('offline', mac))
    conn.commit()
    conn.close()

def get_all_computers():
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT * FROM computers')
    computers = [dict(row) for row in c.fetchall()]
    conn.close()
    return computers

def get_computer_details(mac):
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT * FROM computers WHERE mac_address = ?', (mac,))
    comp = c.fetchone()
    if not comp:
        return None
    
    computer = dict(comp)
    
    c.execute('SELECT * FROM software WHERE computer_mac = ?', (mac,))
    computer['software'] = [dict(row) for row in c.fetchall()]
    
    conn.close()
    return computer
