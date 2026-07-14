from pathlib import Path
import sqlite3
import os

DB_PATH = "db/nifty100.db"
SCHEMA_PATH = "db/schema.sql"

# Delete old database
if os.path.exists(DB_PATH):
    os.remove(DB_PATH)
    print("Old database deleted.")

# Create new database
conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON;")

with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
    conn.executescript(f.read())

conn.commit()
conn.close()

print("Database created successfully.")