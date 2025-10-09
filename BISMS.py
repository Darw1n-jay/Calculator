import sqlite3
import os
from textwrap import dedent

DB_FILE = 'inventory.db'

# --------------------------- Database helpers ---------------------------

def get_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON;')
    return conn


def init_db():
    conn = get_connection()
    c = conn.cursor()

    c.executescript(dedent('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT CHECK(role IN ('admin', 'user')) NOT NULL
    );

    CREATE TABLE IF NOT EXISTS suppliers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        contact TEXT,
        address TEXT
    );

    CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        contact TEXT,
        address TEXT
    );

    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sku TEXT UNIQUE,
        name TEXT NOT NULL,
        description TEXT,
        cost_price REAL DEFAULT 0,
        sell_price REAL DEFAULT 0,
        stock INTEGER DEFAULT 0,
        reorder_level INTEGER DEFAULT 0
    );

    CREATE TABLE IF NOT EXISTS sales (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER,
        total REAL NOT NULL,
        created_at TEXT DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS sale_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sale_id INTEGER REFERENCES sales(id) ON DELETE CASCADE,
        product_id INTEGER REFERENCES products(id),
        quantity INTEGER NOT NULL,
        unit_price REAL NOT NULL,
        subtotal REAL NOT NULL
    );

    CREATE TABLE IF NOT EXISTS stock_movements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER REFERENCES products(id) ON DELETE CASCADE,
        change INTEGER NOT NULL,
        reason TEXT,
        created_at TEXT DEFAULT (datetime('now'))
    );
    '''))

    conn.commit()

    # Create default accounts if empty
    c.execute('SELECT COUNT(*) FROM users')
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO users (username, password, role) VALUES ('admin', 'admin123', 'admin')")
        c.execute("INSERT INTO users (username, password, role) VALUES ('user', 'user123', 'user')")
        conn.commit()
        print("Default users created: admin/admin123 and user/user123")
    conn.close()

# --------------------------- Authentication ---------------------------

def login():
    print('\n--- LOGIN ---')
    username = input('Username: ').strip()
    password = input('Password: ').strip()
    conn = get_connection()
    user = conn.execute('SELECT * FROM users WHERE username=? AND password=?', (username, password)).fetchone()
    conn.close()
    if user:
        print(f"\nWelcome, {user['username']} ({user['role']})!")
        return dict(user)
    else:
        print('Invalid username or password.')
        return None

# --------------------------- Admin Functions ---------------------------

def manage_suppliers():
    print('\n--- Manage Suppliers ---')
    print('1) Add Supplier')
    print('2) View Suppliers')
    choice = input('Select: ').strip()
    conn = get_connection()
    if choice == '1':
        name = input('Name: ')
        contact = input('Contact: ')
        address = input('Address: ')
        try:
            conn.execute('INSERT INTO suppliers (name, contact, address) VALUES (?, ?, ?)', (name, contact, address))
            conn.commit()
            print('Supplier added.')
        except sqlite3.IntegrityError:
            print('Supplier name already exists.')
    elif choice == '2':
        rows = conn.execute('SELECT * FROM suppliers').fetchall()
        for r in rows:
            print(f"[{r['id']}] {r['name']} - {r['contact']} - {r['address']}")
    conn.close()


def manage_customers():
    print('\n--- Manage Customers ---')
    print('1) Add Customer')
    print('2) View Customers')
    choice = input('Select: ').strip()
    conn = get_connection()
    if choice == '1':
        name = input('Name: ')
        contact = input('Contact: ')
        address = input('Address: ')
        conn.execute('INSERT INTO customers (name, contact, address) VALUES (?, ?, ?)', (name, contact, address))
        conn.commit()
        print('Customer added.')
    elif choice == '2':
        rows = conn.execute('SELECT * FROM customers').fetchall()
        for r in rows:
            print(f"[{r['id']}] {r['name']} - {r['contact']} - {r['address']}")
    conn.close()


def manage_products():
    print('\n--- Manage Products ---')
    print('1) Add Product')
    print('2) View Products')
    choice = input('Select: ').strip()
    conn = get_connection()
    if choice == '1':
        sku = input('SKU: ')
        name = input('Name: ')
        desc = input('Description: ')
        cost = float(input('Cost Price: ') or 0)
        sell = float(input('Sell Price: ') or 0)
        stock = int(input('Initial Stock: ') or 0)
        reorder = int(input('Reorder Level: ') or 0)
        conn.execute('INSERT INTO products (sku, name, description, cost_price, sell_price, stock, reorder_level) VALUES (?, ?, ?, ?, ?, ?, ?)',
                     (sku, name, desc, cost, sell, stock, reorder))
        conn.commit()
        print('Product added.')
    elif choice == '2':
        rows = conn.execute('SELECT * FROM products').fetchall()
        for r in rows:
            print(f"[{r['id']}] {r['name']} - Stock: {r['stock']} - Sell: {r['sell_price']}")
    conn.close()


def stock_operations():
    print('\n--- Stock Operations ---')
    print('1) Add Stock')
    print('2) Reduce Stock')
    pid = input('Product ID: ')
    qty = int(input('Quantity: ') or 0)
    if pid and qty:
        conn = get_connection()
        sign = 1 if input('Add or Reduce (a/r): ').lower() == 'a' else -1
        conn.execute('UPDATE products SET stock = stock + ? WHERE id=?', (qty * sign, pid))
        conn.execute('INSERT INTO stock_movements (product_id, change, reason) VALUES (?, ?, ?)', (pid, qty * sign, 'Manual'))
        conn.commit()
        conn.close()
        print('Stock updated.')

# --------------------------- Sales & Reports ---------------------------

def record_sale():
    print('\n--- Record Sale ---')
    customer_id = input('Customer ID (optional): ').strip() or None
    conn = get_connection()
    rows = conn.execute('SELECT * FROM products').fetchall()
    for r in rows:
        print(f"[{r['id']}] {r['name']} - Stock: {r['stock']} - Price: {r['sell_price']}")

    pid = input('Product ID: ').strip()
    qty = int(input('Quantity: ').strip() or 1)
    prod = conn.execute('SELECT * FROM products WHERE id=?', (pid,)).fetchone()
    if not prod:
        print('Invalid product.')
        conn.close()
        return
    if qty > prod['stock']:
        print('Not enough stock.')
        conn.close()
        return
    subtotal = qty * prod['sell_price']
    conn.execute('INSERT INTO sales (customer_id, total) VALUES (?, ?)', (customer_id, subtotal))
    sale_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
    conn.execute('INSERT INTO sale_items (sale_id, product_id, quantity, unit_price, subtotal) VALUES (?, ?, ?, ?, ?)',
                 (sale_id, pid, qty, prod['sell_price'], subtotal))
    conn.execute('UPDATE products SET stock = stock - ? WHERE id=?', (qty, pid))
    conn.commit()
    conn.close()
    print(f'Sale #{sale_id} recorded. Total: {subtotal}')


def view_reports():
    print('\n--- Sales Report ---')
    conn = get_connection()
    rows = conn.execute('SELECT * FROM sales ORDER BY created_at DESC').fetchall()
    total = 0
    for r in rows:
        print(f"Sale #{r['id']} | Date: {r['created_at']} | Total: {r['total']}")
        total += r['total']
    print(f'\nTotal Sales: {total}')
    conn.close()

# --------------------------- Main Menu ---------------------------

def main_menu(user):
    while True:
        print('\n=== Business Inventory & Sales Management ===')
        if user['role'] == 'admin':
            print('1) Manage Suppliers')
            print('2) Manage Customers')
            print('3) Manage Products')
            print('4) Stock Operations')
            print('5) Record Sale')
            print('6) Reports')
            print('0) Logout')
        else:
            print('1) Record Sale')
            print('2) Reports')
            print('0) Logout')

        choice = input('Select: ').strip()

        if user['role'] == 'admin':
            if choice == '1':
                manage_suppliers()
            elif choice == '2':
                manage_customers()
            elif choice == '3':
                manage_products()
            elif choice == '4':
                stock_operations()
            elif choice == '5':
                record_sale()
            elif choice == '6':
                view_reports()
            elif choice == '0':
                break
            else:
                print('Invalid.')
        else:
            if choice == '1':
                record_sale()
            elif choice == '2':
                view_reports()
            elif choice == '0':
                break
            else:
                print('Invalid.')

# --------------------------- Entry Point ---------------------------

if __name__ == '__main__':
    init_db()
    user = None
    while not user:
        user = login()
    main_menu(user)