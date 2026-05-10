# database.py
# Database initialization, connection helpers, and seed data
# for the Sports Day Registration System.

import sqlite3
from datetime import datetime
from werkzeug.security import generate_password_hash


DATABASE = 'sports_day.db'


def get_db():
    """Open a new database connection with Row factory for dict-like access."""
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")  # enforce FK constraints
    return db


def close_db(db):
    """Safely close the database connection."""
    if db is not None:
        db.close()


def init_db():
    """Create all tables and seed initial data if the database is fresh."""
    db = get_db()

    # ---- Create Tables ----
    db.executescript('''
        CREATE TABLE IF NOT EXISTS users (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            email       TEXT NOT NULL UNIQUE,
            phone       TEXT NOT NULL,
            password    TEXT NOT NULL,
            role        TEXT DEFAULT 'student',
            created_at  TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS sports (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE,
            description TEXT,
            rules       TEXT,
            fee         REAL NOT NULL DEFAULT 0,
            max_players INTEGER DEFAULT 20,
            venue       TEXT,
            event_date  TEXT,
            is_active   INTEGER DEFAULT 1,
            jazzcash_accounts TEXT DEFAULT '0312-4567890 (Sports Day Fund)',
            created_at  TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS registrations (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id         INTEGER NOT NULL,
            sport_id        INTEGER NOT NULL,
            payment_ref     TEXT,
            payment_status  TEXT DEFAULT 'pending',
            registered_at   TEXT NOT NULL,
            FOREIGN KEY (user_id)  REFERENCES users(id),
            FOREIGN KEY (sport_id) REFERENCES sports(id),
            UNIQUE(user_id, sport_id)
        );
    ''')

    # ---- Seed admin user if not exists ----
    admin = db.execute("SELECT id FROM users WHERE email = ?",
                       ('admin@sportsday.edu',)).fetchone()
    if not admin:
        now = datetime.now().isoformat()
        db.execute(
            "INSERT INTO users (name, email, phone, password, role, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                'Admin',
                'admin@sportsday.edu',
                '0300-0000000',
                generate_password_hash('admin123'),
                'admin',
                now
            )
        )

    # ---- Seed sports if table is empty ----
    count = db.execute("SELECT COUNT(*) FROM sports").fetchone()[0]
    if count == 0:
        now = datetime.now().isoformat()
        sports_data = [
            (
                'Cricket',
                'A classic gentleman\'s game played between two teams of 11 players each.',
                '1. Each team must consist of exactly 11 players.\n'
                '2. All players must be enrolled BSCS students (verified by student ID).\n'
                '3. Match format: 10 overs per side.\n'
                '4. Protective gear (helmet, pads) is mandatory for batsmen.\n'
                '5. No professional or outside players are permitted.\n'
                '6. The umpire\'s decision is final.\n'
                '7. Disputes must be raised before the next ball is bowled.\n'
                '8. Registration fee of PKR 500 must be paid before match day.',
                500, 22, 'Main Ground, Block A', '2026-06-15', now
            ),
            (
                'Badminton (Singles)',
                'A fast-paced racquet sport played indoors between two players.',
                '1. Matches are best of 3 sets, each set to 21 points.\n'
                '2. Players must bring their own racquets.\n'
                '3. Shuttlecocks will be provided by the organizers.\n'
                '4. Players must wear non-marking indoor shoes.\n'
                '5. The referee\'s decision is final.\n'
                '6. Registration fee of PKR 300 must be paid before match day.',
                300, 4, 'Indoor Court, Sports Complex', '2026-06-16', now
            ),
            (
                'Table Tennis (Singles)',
                'An indoor sport requiring quick reflexes and precision.',
                '1. Matches are best of 5 sets, each set to 11 points.\n'
                '2. Players must bring their own paddles.\n'
                '3. Official ITTF balls will be used.\n'
                '4. Let serves will be replayed.\n'
                '5. The referee\'s decision is final.\n'
                '6. Registration fee of PKR 200 must be paid before match day.',
                200, 2, 'Indoor Hall, Main Block', '2026-06-17', now
            ),
            (
                'Basketball (5v5)',
                'A high-energy team sport played on a hardwood court.',
                '1. Each team must have exactly 5 players on the court.\n'
                '2. Four 10-minute quarters.\n'
                '3. Standard FIBA rules apply.\n'
                '4. Players must wear proper basketball shoes.\n'
                '5. No jewelry or accessories allowed during play.\n'
                '6. Registration fee of PKR 350 must be paid before match day.',
                350, 6, 'Basketball Court, Block A', '2026-06-18', now
            ),
            (
                'Football (7v7)',
                'A thrilling outdoor sport played on the university football ground.',
                '1. Each team must have exactly 7 players on the field.\n'
                '2. Two 20-minute halves.\n'
                '3. Shin guards are mandatory for all players.\n'
                '4. Cleats/studs are required.\n'
                '5. No slide tackles allowed.\n'
                '6. The referee\'s decision is final.\n'
                '7. Registration fee of PKR 400 must be paid before match day.',
                400, 14, 'Football Ground, Block B', '2026-06-19', now
            ),
        ]

        for sport in sports_data:
            db.execute(
                "INSERT INTO sports (name, description, rules, fee, max_players, "
                "venue, event_date, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                sport
            )

    db.commit()
    close_db(db)
