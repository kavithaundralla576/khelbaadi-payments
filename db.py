import sqlite3

def connect(path="app.db"):
    con = sqlite3.connect(path)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript("""
    CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY,
        customer TEXT NOT NULL,
        amount_paise INTEGER NOT NULL CHECK (amount_paise > 0)
    );
    CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY,
        booking_id INTEGER NOT NULL REFERENCES bookings(id),
        amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
        status TEXT NOT NULL DEFAULT 'started'
            CHECK (status IN ('started', 'paid', 'cancelled')),
        payment_number TEXT NOT NULL UNIQUE,
        refunded_paise INTEGER NOT NULL DEFAULT 0
            CHECK (refunded_paise BETWEEN 0 AND amount_paise)
    );
    """)
    return con

if __name__ == "__main__":
    connect().close()
    print("Tables ready")
