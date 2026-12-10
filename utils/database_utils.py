import sqlite3, os
from datetime import datetime

DB_PATH = "marketplace.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users(
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 name TEXT, email TEXT, password TEXT, role TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS products(
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 name TEXT, description TEXT,
                 price REAL, image TEXT, seller TEXT,
                 barcode TEXT, timestamp TEXT)""")
    conn.commit(); conn.close()

def add_user(name, email, password, role):
    conn = sqlite3.connect(DB_PATH); c = conn.cursor()
    c.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
              (name, email, password, role))
    conn.commit(); conn.close()

def get_user(email, password):
    conn = sqlite3.connect(DB_PATH); c = conn.cursor()
    c.execute("SELECT * FROM users WHERE email=? AND password=?", (email, password))
    user = c.fetchone(); conn.close(); return user

def save_product(name, desc, price, image, seller, barcode):
    conn = sqlite3.connect(DB_PATH); c = conn.cursor()
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("""INSERT INTO products(name,description,price,image,seller,barcode,timestamp)
                 VALUES(?,?,?,?,?,?,?)""", (name, desc, price, image, seller, barcode, ts))
    conn.commit(); conn.close()

def get_all_products():
    conn = sqlite3.connect(DB_PATH); c = conn.cursor()
    c.execute("SELECT * FROM products")
    rows = c.fetchall(); conn.close(); return rows
