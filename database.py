
import os
import sqlite3
from datetime import datetime


# =====================================================
# 1. DATABASE CONFIGURATION
# =====================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "finsave.db")


def get_connection():
    """
    Tạo kết nối SQLite.
    Row factory cho phép truy cập dữ liệu bằng tên cột.
    """

    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row

    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")

    return conn


def get_current_time():
    return datetime.now().isoformat(timespec="seconds")


# =====================================================
# 2. INITIALIZE DATABASE
# =====================================================

def init_db():
    """
    Khởi tạo các bảng cần thiết cho FinSave.
    Không xóa dữ liệu cũ nếu bảng đã tồn tại.
    """

    conn = get_connection()

    try:
        cursor = conn.cursor()

        # ---------------------------------------------
        # USERS
        # ---------------------------------------------

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'user',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ---------------------------------------------
        # CALCULATIONS
        # ---------------------------------------------

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS calculations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                calculation_type TEXT NOT NULL,
                principal REAL NOT NULL DEFAULT 0,
                interest_rate REAL NOT NULL DEFAULT 0,
                duration REAL NOT NULL DEFAULT 0,
                interest REAL NOT NULL DEFAULT 0,
                future_value REAL NOT NULL DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (user_id)
                    REFERENCES users(id)
                    ON DELETE SET NULL
            )
        """)

        # ---------------------------------------------
        # SAVINGS GOALS
        # ---------------------------------------------

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS savings_goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                goal_name TEXT NOT NULL,
                target_amount REAL NOT NULL DEFAULT 0,
                current_amount REAL NOT NULL DEFAULT 0,
                deadline TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE
            )
        """)

        # ---------------------------------------------
        # INTEREST RATES
        # ---------------------------------------------

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS interest_rates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bank_name TEXT NOT NULL,
                term_months INTEGER NOT NULL,
                interest_rate REAL NOT NULL,
                note TEXT DEFAULT '',
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,

                UNIQUE(bank_name, term_months)
            )
        """)

        # ---------------------------------------------
        # SETTINGS
        # ---------------------------------------------

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                setting_key TEXT NOT NULL UNIQUE,
                setting_value TEXT
            )
        """)

        # ---------------------------------------------
        # INDEXES
        # ---------------------------------------------

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_calculations_user
            ON calculations(user_id)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_goals_user
            ON savings_goals(user_id)
        """)

        conn.commit()

    finally:
        conn.close()


# =====================================================
# 3. CALCULATION HISTORY
# =====================================================

def save_calculation(
    user_id,
    calculation_type,
    principal,
    interest_rate,
    duration,
    interest,
    future_value
):
    """
    Lưu kết quả tính toán.
    """

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO calculations (
                user_id,
                calculation_type,
                principal,
                interest_rate,
                duration,
                interest,
                future_value,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id,
            calculation_type,
            principal,
            interest_rate,
            duration,
            interest,
            future_value,
            get_current_time()
        ))

        conn.commit()

        return cursor.lastrowid

    finally:
        conn.close()


def get_recent_calculations(limit=5, user_id=None):
    """
    Lấy các phép tính gần đây.

    Nếu truyền user_id thì chỉ lấy dữ liệu của người đó.
    Nếu không truyền user_id thì lấy toàn bộ dữ liệu.
    """

    conn = get_connection()

    try:
        cursor = conn.cursor()

        if user_id is not None:

            cursor.execute("""
                SELECT *
                FROM calculations
                WHERE user_id = ?
                ORDER BY created_at DESC
                LIMIT ?
            """, (user_id, limit))

        else:

            cursor.execute("""
                SELECT *
                FROM calculations
                ORDER BY created_at DESC
                LIMIT ?
            """, (limit,))

        return [dict(row) for row in cursor.fetchall()]

    finally:
        conn.close()


def delete_calculation(calculation_id, user_id=None):
    """
    Xóa một phép tính.
    Có user_id thì chỉ xóa bản ghi của người đó.
    """

    conn = get_connection()

    try:
        cursor = conn.cursor()

        if user_id is not None:

            cursor.execute("""
                DELETE FROM calculations
                WHERE id = ? AND user_id = ?
            """, (calculation_id, user_id))

        else:

            cursor.execute("""
                DELETE FROM calculations
                WHERE id = ?
            """, (calculation_id,))

        conn.commit()

        return cursor.rowcount > 0

    finally:
        conn.close()


def get_dashboard_summary(user_id=None):
    """
    Thống kê tổng quan.
    Có thể lọc theo từng người dùng.
    """

    conn = get_connection()

    try:
        cursor = conn.cursor()

        if user_id is not None:

            cursor.execute("""
                SELECT
                    COUNT(*) AS total_calculations,
                    COALESCE(SUM(principal), 0) AS total_principal,
                    COALESCE(SUM(interest), 0) AS total_interest,
                    COALESCE(SUM(future_value), 0) AS total_future_value
                FROM calculations
                WHERE user_id = ?
            """, (user_id,))

        else:

            cursor.execute("""
                SELECT
                    COUNT(*) AS total_calculations,
                    COALESCE(SUM(principal), 0) AS total_principal,
                    COALESCE(SUM(interest), 0) AS total_interest,
                    COALESCE(SUM(future_value), 0) AS total_future_value
                FROM calculations
            """)

        row = cursor.fetchone()

        return dict(row)

    finally:
        conn.close()


# =====================================================
# 4. SAVINGS GOALS
# =====================================================

def add_savings_goal(
    user_id,
    goal_name,
    target_amount,
    current_amount,
    deadline
):
    """
    Tạo mục tiêu tiết kiệm mới.
    """

    if target_amount <= 0:
        raise ValueError("Số tiền mục tiêu phải lớn hơn 0.")

    if current_amount < 0:
        raise ValueError("Số tiền hiện có không hợp lệ.")

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO savings_goals (
                user_id,
                goal_name,
                target_amount,
                current_amount,
                deadline,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            user_id,
            goal_name,
            target_amount,
            current_amount,
            str(deadline),
            get_current_time()
        ))

        conn.commit()

        return cursor.lastrowid

    finally:
        conn.close()


def get_savings_goals(user_id=None):
    """
    Lấy danh sách mục tiêu tiết kiệm.

    Nếu có user_id: chỉ lấy mục tiêu của người đó.
    Nếu không có user_id: lấy tất cả mục tiêu.
    """

    conn = get_connection()

    try:
        cursor = conn.cursor()

        if user_id is not None:

            cursor.execute("""
                SELECT *
                FROM savings_goals
                WHERE user_id = ?
                ORDER BY created_at DESC
            """, (user_id,))

        else:

            cursor.execute("""
                SELECT *
                FROM savings_goals
                ORDER BY created_at DESC
            """)

        return [dict(row) for row in cursor.fetchall()]

    finally:
        conn.close()


def update_savings_goal(
    goal_id,
    current_amount,
    user_id
):
    """
    Cập nhật số tiền hiện có của mục tiêu.

    Chỉ người sở hữu mục tiêu mới được cập nhật.
    """

    if current_amount < 0:
        raise ValueError("Số tiền hiện có không được âm.")

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE savings_goals
            SET current_amount = ?
            WHERE id = ? AND user_id = ?
        """, (
            current_amount,
            goal_id,
            user_id
        ))

        conn.commit()

        return cursor.rowcount > 0

    finally:
        conn.close()


def delete_savings_goal(goal_id, user_id):
    """
    Xóa mục tiêu tiết kiệm.

    Chỉ người sở hữu mục tiêu mới được xóa.
    """

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            DELETE FROM savings_goals
            WHERE id = ? AND user_id = ?
        """, (
            goal_id,
            user_id
        ))

        conn.commit()

        return cursor.rowcount > 0

    finally:
        conn.close()


# =====================================================
# 5. INTEREST RATE MANAGEMENT
# =====================================================

def add_interest_rate(
    bank_name,
    term_months,
    interest_rate,
    note=""
):
    """
    Thêm hoặc cập nhật lãi suất ngân hàng.
    """

    bank_name = str(bank_name).strip()

    if not bank_name:
        raise ValueError("Tên ngân hàng không được để trống.")

    if term_months <= 0:
        raise ValueError("Kỳ hạn phải lớn hơn 0.")

    if interest_rate < 0:
        raise ValueError("Lãi suất không được âm.")

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO interest_rates (
                bank_name,
                term_months,
                interest_rate,
                note,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?)

            ON CONFLICT(bank_name, term_months)
            DO UPDATE SET
                interest_rate = excluded.interest_rate,
                note = excluded.note,
                updated_at = excluded.updated_at
        """, (
            bank_name,
            term_months,
            interest_rate,
            note,
            get_current_time()
        ))

        conn.commit()

        return True

    finally:
        conn.close()


def get_interest_rates():
    """
    Lấy danh sách lãi suất ngân hàng.
    """

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT *
            FROM interest_rates
            ORDER BY bank_name, term_months
        """)

        return [dict(row) for row in cursor.fetchall()]

    finally:
        conn.close()


def delete_interest_rate(rate_id):
    """
    Xóa một mức lãi suất.
    """

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            DELETE FROM interest_rates
            WHERE id = ?
        """, (rate_id,))

        conn.commit()

        return cursor.rowcount > 0

    finally:
        conn.close()


# Tên hàm tương thích với một số phiên bản trang Admin.

def save_interest_rate(
    bank_name,
    term_months,
    interest_rate,
    note=""
):
    return add_interest_rate(
        bank_name,
        term_months,
        interest_rate,
        note
    )


def remove_interest_rate(rate_id):
    return delete_interest_rate(rate_id)


# =====================================================
# 6. SETTINGS
# =====================================================

def set_setting(setting_key, setting_value):
    """
    Lưu hoặc cập nhật một cài đặt hệ thống.
    """

    conn = get_connection()

    try:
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
        """, (
            setting_key,
            str(setting_value)
        ))

        conn.commit()

        return True

    finally:
        conn.close()


def get_setting(setting_key, default=None):
    """
    Lấy giá trị cài đặt.
    """

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT setting_value
            FROM settings
            WHERE setting_key = ?
        """, (setting_key,))

        row = cursor.fetchone()

        if row is None:
            return default

        return row["setting_value"]

    finally:
        conn.close()


# =====================================================
# 7. ADMIN STATISTICS
# =====================================================

def get_database_statistics():
    """
    Thống kê số lượng dữ liệu trong các bảng.
    """

    conn = get_connection()

    try:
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

        return statistics

    finally:
        conn.close()


def get_database_counts():
    """
    Tên hàm tương thích với trang Admin.
    """

    return get_database_statistics()


def get_user_calculation_counts():
    """
    Thống kê số lượt tính toán của từng người dùng.
    """

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                users.username,
                COUNT(calculations.id) AS total_calculations
            FROM users
            LEFT JOIN calculations
                ON users.id = calculations.user_id
            GROUP BY users.id, users.username
            ORDER BY total_calculations DESC
        """)

        return [dict(row) for row in cursor.fetchall()]

    finally:
        conn.close()


# =====================================================
# 8. STARTUP
# =====================================================

# Có thể gọi init_db() từ app.py.
# Gọi lại hàm này cũng an toàn vì sử dụng
# CREATE TABLE IF NOT EXISTS.

