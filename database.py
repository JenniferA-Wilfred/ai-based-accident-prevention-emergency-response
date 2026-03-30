import sqlite3
from datetime import datetime

DB_FILE = "system_logs.db"


def init_db():
    """
    Initialize the SQLite database and create logs table if it doesn't exist.
    """
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT,
                    heart_rate INTEGER,
                    drowsy_status TEXT,
                    alcohol_status TEXT,
                    alarm_triggered BOOLEAN,
                    emergency_activated BOOLEAN,
                    latitude REAL,
                    longitude REAL
                )
            """)

            conn.commit()
            print("[DATABASE] Logs table ready.")

    except Exception as e:
        print(f"[DATABASE ERROR] Failed to initialize database: {e}")


def log_event(heart_rate, drowsy_status, alcohol_status,
              alarm_triggered, emergency_activated,
              latitude, longitude):
    """
    Insert a monitoring event into the logs table.
    """

    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()

            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            cursor.execute("""
                INSERT INTO logs (
                    timestamp,
                    heart_rate,
                    drowsy_status,
                    alcohol_status,
                    alarm_triggered,
                    emergency_activated,
                    latitude,
                    longitude
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                timestamp,
                heart_rate,
                drowsy_status,
                alcohol_status,
                alarm_triggered,
                emergency_activated,
                latitude,
                longitude
            ))

            conn.commit()

            print(f"[LOGGED] {timestamp} | HR:{heart_rate} | Drowsy:{drowsy_status} | Alcohol:{alcohol_status}")

    except Exception as e:
        print(f"[DATABASE ERROR] Failed to log event: {e}")


def fetch_all_logs(limit=20):
    """
    Fetch latest logs for monitoring dashboard.
    """

    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()

            cursor.execute("""
                SELECT * FROM logs
                ORDER BY id DESC
                LIMIT ?
            """, (limit,))

            rows = cursor.fetchall()

            return rows

    except Exception as e:
        print(f"[DATABASE ERROR] Failed to fetch logs: {e}")
        return []


def fetch_emergency_events():
    """
    Retrieve only emergency activated events.
    """

    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()

            cursor.execute("""
                SELECT * FROM logs
                WHERE emergency_activated = 1
                ORDER BY id DESC
            """)

            rows = cursor.fetchall()

            return rows

    except Exception as e:
        print(f"[DATABASE ERROR] Failed to fetch emergency events: {e}")
        return []


def clear_logs():
    """
    Clear all logs (for testing purposes).
    """

    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()

            cursor.execute("DELETE FROM logs")

            conn.commit()

            print("[DATABASE] All logs cleared.")

    except Exception as e:
        print(f"[DATABASE ERROR] Failed to clear logs: {e}")


# Initialize DB automatically when script runs
if __name__ == "__main__":
    init_db()

    # Example test entry
    log_event(
        heart_rate=78,
        drowsy_status="Normal",
        alcohol_status="No Alcohol",
        alarm_triggered=False,
        emergency_activated=False,
        latitude=19.0760,
        longitude=72.8777
    )

    logs = fetch_all_logs()

    for log in logs:
        print(log)