import sqlite3

# Connect to database (or create if not exists)
conn = sqlite3.connect("patient_management.db")
cursor = conn.cursor()

# Create patients table
cursor.execute("""
CREATE TABLE IF NOT EXISTS patients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    age INTEGER,
    gender TEXT,
    date_registered TEXT,
    pregnancies INTEGER,
    glucose REAL,
    blood_pressure REAL,
    skin_thickness REAL,
    insulin REAL,
    bmi REAL,
    diabetes_pedigree_function REAL
)
""")

conn.commit()
conn.close()

print("Database and table created successfully.")