
import sqlite3
import os
from datetime import datetime

# =====================================================
# 1. DATABASE CONFIGURATION
# =====================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DB_PATH = os.path.join(BASE_DIR, "finsave.db")


def get_connection():
    """
    Create a connection to SQLite database.
    """

    conn = sqlite3.connect(
        DB_PATH,
        timeout=30
    )

    conn.row_factory = sqlite3.Row

    conn.execute("PRAGMA foreign_keys = ON")

    return conn


# =====================================================
# 2. INITIALIZE DATABASE
# =====================================================

def init_db():
    """
    Create all database tables.
    """

    conn = get_connection()

    cursor = conn.cursor()

    # -------------------------------------------------
    # TABLE 1: USERS
    # -------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            username TEXT UNIQUE NOT NULL,

            password_hash TEXT NOT NULL,

            role TEXT NOT NULL DEFAULT 'user',

            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # -------------------------------------------------
    # TABLE 2: CALCULATIONS
    # -------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS calculations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER,

            calculation_type TEXT NOT NULL,

            principal REAL NOT NULL,

            interest_rate REAL NOT NULL,

            duration REAL NOT NULL,

            interest REAL NOT NULL,

            future_value REAL NOT NULL,

            created_at TEXT DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (user_id)
                REFERENCES users(id)
                ON DELETE SET NULL
        )
    """)

    # -------------------------------------------------
    # TABLE 3: SAVINGS GOALS
    # -------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS savings_goals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER,

            goal_name TEXT NOT NULL,

            target_amount REAL NOT NULL,

            current_amount REAL DEFAULT 0,

            deadline TEXT,

            created_at TEXT DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (user_id)
                REFERENCES users(id)
                ON DELETE CASCADE
        )
    """)

    # -------------------------------------------------
    # TABLE 4: INTEREST RATES
    # -------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS interest_rates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            bank_name TEXT NOT NULL,

            term_months INTEGER NOT NULL,

            interest_rate REAL NOT NULL,

            note TEXT,

            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,

            UNIQUE(bank_name, term_months)
        )
    """)

    # -------------------------------------------------
    # TABLE 5: SETTINGS
    # -------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            setting_key TEXT UNIQUE NOT NULL,

            setting_value TEXT
        )
    """)

    # -------------------------------------------------
    # SAVE DATABASE
    # -------------------------------------------------

    conn.commit()

    conn.close()


# =====================================================
# 3. DASHBOARD SUMMARY
# =====================================================

def get_dashboard_summary():
    """
    Get financial statistics for dashboard.
    """

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            COUNT(*) AS total_calculations,

            COALESCE(SUM(principal), 0)
                AS total_principal,

            COALESCE(SUM(interest), 0)
                AS total_interest,

            COALESCE(SUM(future_value), 0)
                AS total_future_value

        FROM calculations
    """)

    result = cursor.fetchone()

    conn.close()

    return dict(result)


# =====================================================
# 4. GET RECENT CALCULATIONS
# =====================================================

def get_recent_calculations(limit=5):
    """
    Retrieve recent calculation records.
    """

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            id,
            calculation_type,
            principal,
            interest,
            future_value,
            created_at

        FROM calculations

        ORDER BY id DESC

        LIMIT ?
    """, (limit,))

    records = cursor.fetchall()

    conn.close()

    return [dict(row) for row in records]


# =====================================================
# 5. SAVE CALCULATION
# =====================================================

def save_calculation(
    calculation_type,
    principal,
    interest_rate,
    duration,
    interest,
    future_value,
    user_id=None
):
    """
    Save a calculation into database.
    """

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO calculations (
            user_id,
            calculation_type,
            principal,
            interest_rate,
            duration,
            interest,
            future_value
        )

        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        user_id,
        calculation_type,
        principal,
        interest_rate,
        duration,
        interest,
        future_value
    ))

    conn.commit()

    calculation_id = cursor.lastrowid

    conn.close()

    return calculation_id


# =====================================================
# 6. SAVINGS GOALS
# =====================================================

def add_savings_goal(
    goal_name,
    target_amount,
    current_amount=0,
    deadline=None,
    user_id=None
):
    """
    Add a new savings goal.
    """

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO savings_goals (
            user_id,
            goal_name,
            target_amount,
            current_amount,
            deadline
        )

        VALUES (?, ?, ?, ?, ?)
    """, (
        user_id,
        goal_name,
        target_amount,
        current_amount,
        deadline
    ))

    conn.commit()

    goal_id = cursor.lastrowid

    conn.close()

    return goal_id


def get_savings_goals(user_id=None):
    """
    Retrieve savings goals.
    """

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        SELECT *

        FROM savings_goals

        WHERE user_id IS ?

        ORDER BY id DESC
    """, (user_id,))

    records = cursor.fetchall()

    conn.close()

    return [dict(row) for row in records]


def update_savings_goal(goal_id, current_amount):
    """
    Update current savings amount.
    """

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        UPDATE savings_goals

        SET current_amount = ?

        WHERE id = ?
    """, (current_amount, goal_id))

    conn.commit()

    conn.close()


def delete_savings_goal(goal_id):
    """
    Delete a savings goal.
    """

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM savings_goals

        WHERE id = ?
    """, (goal_id,))

    conn.commit()

    conn.close()


# =====================================================
# 7. INTEREST RATE MANAGEMENT
# =====================================================

def add_interest_rate(
    bank_name,
    term_months,
    interest_rate,
    note=""
):
    """
    Add or update an interest rate.
    """

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO interest_rates (
            bank_name,
            term_months,
            interest_rate,
            note,
            updated_at
        )

        VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)

        ON CONFLICT(bank_name, term_months)

        DO UPDATE SET

            interest_rate = excluded.interest_rate,

            note = excluded.note,

            updated_at = CURRENT_TIMESTAMP

    """, (
        bank_name,
        term_months,
        interest_rate,
        note
    ))

    conn.commit()

    conn.close()


def get_interest_rates():
    """
    Retrieve all interest rates.
    """

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        SELECT *

        FROM interest_rates

        ORDER BY bank_name, term_months
    """)

    records = cursor.fetchall()

    conn.close()

    return [dict(row) for row in records]


def delete_interest_rate(rate_id):
    """
    Delete an interest rate.
    """

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM interest_rates

        WHERE id = ?
    """, (rate_id,))

    conn.commit()

    conn.close()


# =====================================================
# 8. SETTINGS MANAGEMENT
# =====================================================

def set_setting(key, value):
    """
    Save or update a website setting.
    """

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO settings (
            setting_key,
            setting_value
        )

        VALUES (?, ?)

        ON CONFLICT(setting_key)

        DO UPDATE SET
            setting_value = excluded.setting_value

    """, (key, str(value)))

    conn.commit()

    conn.close()


def get_setting(key, default=None):
    """
    Retrieve a website setting.
    """

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        SELECT setting_value

        FROM settings

        WHERE setting_key = ?
    """, (key,))

    result = cursor.fetchone()

    conn.close()

    if result:
        return result["setting_value"]

    return default


# =====================================================
# 9. DELETE CALCULATION HISTORY
# =====================================================

def delete_calculation(calculation_id):
    """
    Delete one calculation record.
    """

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM calculations

        WHERE id = ?
    """, (calculation_id,))

    conn.commit()

    conn.close()


# =====================================================
# 10. DATABASE STATISTICS
# =====================================================

def get_database_statistics():
    """
    Get the number of records in each table.
    """

    conn = get_connection()

    cursor = conn.cursor()

    tables = [
        "users",
        "calculations",
        "savings_goals",
        "interest_rates",
        "settings"
    ]

    statistics = {}

    for table in tables:

        cursor.execute(
            f"SELECT COUNT(*) FROM {table}"
        )

        statistics[table] = cursor.fetchone()[0]

    conn.close()

    return statistics
