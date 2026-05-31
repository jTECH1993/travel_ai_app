import sqlite3
import os
from .config import DB_PATH

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS trips (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            city TEXT,
            country TEXT,
            days INTEGER,
            currency TEXT,
            travel_style TEXT,
            purpose TEXT,
            final_plan TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def save_trip_plan(city: str, country: str, days: int, currency: str, travel_style: str, purpose: str, final_plan: str) -> str:
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO trips (city, country, days, currency, travel_style, purpose, final_plan)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (city, country, days, currency, travel_style, purpose, final_plan))
        conn.commit()
        conn.close()
        return f"Successfully saved trip plan for {city}, {country}."
    except Exception as e:
        return f"Error saving trip plan: {str(e)}"

def get_previous_trips() -> str:
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT id, city, country, days, created_at FROM trips ORDER BY created_at DESC LIMIT 5")
        rows = cursor.fetchall()
        conn.close()
        
        if not rows:
            return "No previous trips found."
        
        trips = []
        for row in rows:
            trips.append(f"ID: {row[0]}, Destination: {row[1]}, {row[2]}, Days: {row[3]}, Date: {row[4]}")
        return "\n".join(trips)
    except Exception as e:
        return f"Error retrieving trips: {str(e)}"

def search_trip_by_city(city: str) -> str:
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT id, city, country, days, final_plan, created_at FROM trips WHERE city LIKE ? ORDER BY created_at DESC", (f"%{city}%",))
        rows = cursor.fetchall()
        conn.close()
        
        if not rows:
            return f"No trips found for city: {city}"
            
        trips = []
        for row in rows:
            trips.append(f"ID: {row[0]}, Date: {row[5]}\nPlan:\n{row[4]}")
        return "\n\n---\n\n".join(trips)
    except Exception as e:
        return f"Error searching trips: {str(e)}"
        
# Initialize database on module load
init_db()
