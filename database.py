
import streamlit as st
from supabase import create_client
from datetime import datetime, timezone


# =========================================================
# 1. SUPABASE CONNECTION
# =========================================================

@st.cache_resource
def get_supabase_client():
    """Tạo kết nối Supabase bằng Secret key phía máy chủ."""

    try:
        url = st.secrets.get("SUPABASE_URL", "")
        key = st.secrets.get("SUPABASE_SECRET_KEY", "")

        if not url or not key:
            raise ValueError(
                "Thiếu SUPABASE_URL hoặc SUPABASE_SECRET_KEY "
                "trong Streamlit Secrets."
            )

        return create_client(url.strip(), key.strip())

    except Exception as e:
        raise RuntimeError(f"Không thể kết nối Supabase: {e}") from e


def get_supabase():
    """Tên hàm tương thích với các file khác."""
    return get_supabase_client()


def init_db():
    """
    Supabase đã có bảng được tạo bằng SQL Editor.
    Hàm này kiểm tra kết nối, không tạo lại bảng.
    """
    return get_supabase_client()


# =========================================================
# 2. COMMON HELPERS
# =========================================================

def _client():
    return get_supabase_client()


def _first(response):
    """Lấy bản ghi đầu tiên từ kết quả Supabase."""
    data = response.data or []
    return data[0] if data else None


def _number(value):
    """Chuyển giá trị số về float an toàn."""
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


# =========================================================
# 3. USER MANAGEMENT
# =========================================================

def get_user_by_id(user_id):
    response = (
        _client()
        .table("users")
        .select("*")
        .eq("id", user_id)
        .limit(1)
        .execute()
    )
    return _first(response)


def get_user_by_username(username):
    response = (
        _client()
        .table("users")
        .select("*")
        .eq("username", username)
        .limit(1)
        .execute()
    )
    return _first(response)


def create_user_record(username, password_hash, role="user"):
    """
    Tạo tài khoản.
    Không cho phép đăng ký công khai với quyền admin.
    """
    if role != "user":
        raise ValueError("Không được tự đăng ký tài khoản Admin.")

    response = (
        _client()
        .table("users")
        .insert({
            "username": username,
            "password_hash": password_hash,
            "role": "user"
        })
        .execute()
    )
    return _first(response)


def get_all_users():
    response = (
        _client()
        .table("users")
        .select("id, username, role, created_at")
        .order("created_at", desc=True)
        .execute()
    )
    return response.data or []


def update_user_role(user_id, role):
    if role not in ("user", "admin"):
        raise ValueError("Vai trò không hợp lệ.")

    response = (
        _client()
        .table("users")
        .update({"role": role})
        .eq("id", user_id)
        .execute()
    )
    return response.data or []


# =========================================================
# 4. CALCULATION HISTORY
# =========================================================

def save_calculation(
    user_id,
    calculation_type,
    principal,
    interest_rate,
    duration,
    interest,
    future_value
):
    """Lưu kết quả tính toán của người dùng."""

    record = {
        "user_id": user_id,
        "calculation_type": calculation_type,
        "principal": _number(principal),
        "interest_rate": _number(interest_rate),
        "duration": _number(duration),
        "interest": _number(interest),
        "future_value": _number(future_value),
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    response = (
        _client()
        .table("calculations")
        .insert(record)
        .execute()
    )
    return _first(response)


def get_recent_calculations(limit=5, user_id=None):
    """Lấy các phép tính gần đây."""

    query = (
        _client()
        .table("calculations")
        .select("*")
    )

    if user_id is not None:
        query = query.eq("user_id", user_id)

    response = (
        query
        .order("created_at", desc=True)
        .limit(limit)
        .execute()
    )

    return response.data or []


def get_calculations(user_id=None):
    """Lấy toàn bộ lịch sử; truyền user_id để lọc theo tài khoản."""

    query = _client().table("calculations").select("*")

    if user_id is not None:
        query = query.eq("user_id", user_id)

    response = query.order("created_at", desc=True).execute()
    return response.data or []


def delete_calculation(calculation_id, user_id=None):
    """Xóa một phép tính. Có thể giới hạn theo chủ sở hữu."""

    query = (
        _client()
        .table("calculations")
        .delete()
        .eq("id", calculation_id)
    )

    if user_id is not None:
        query = query.eq("user_id", user_id)

    response = query.execute()
    return response.data or []


def delete_all_calculations(user_id):
    """Xóa toàn bộ lịch sử của một người dùng."""

    response = (
        _client()
        .table("calculations")
        .delete()
        .eq("user_id", user_id)
        .execute()
    )
    return response.data or []


# =========================================================
# 5. DASHBOARD STATISTICS
# =========================================================

def get_dashboard_summary(user_id=None):
    """
    Thống kê tổng quan.
    Truyền user_id để chỉ thống kê dữ liệu của người đó.
    Không truyền user_id nếu cần thống kê toàn hệ thống (Admin).
    """

    records = get_calculations(user_id=user_id)

    total_calculations = len(records)
    total_principal = sum(
        _number(item.get("principal")) for item in records
    )
    total_interest = sum(
        _number(item.get("interest")) for item in records
    )
    total_future_value = sum(
        _number(item.get("future_value")) for item in records
    )

    return {
        "total_calculations": total_calculations,
        "total_principal": total_principal,
        "total_interest": total_interest,
        "total_future_value": total_future_value,

        # Các tên bổ sung để tiện dùng ở Dashboard
        "calculations": total_calculations,
        "principal": total_principal,
        "interest": total_interest,
        "future_value": total_future_value
    }


# =========================================================
# 6. SAVINGS GOALS
# =========================================================

def add_savings_goal(
    user_id,
    goal_name,
    target_amount,
    current_amount=0,
    deadline=None
):
    if user_id is None:
        raise ValueError("Cần user_id để tạo mục tiêu tiết kiệm.")

    record = {
        "user_id": user_id,
        "goal_name": goal_name,
        "target_amount": _number(target_amount),
        "current_amount": _number(current_amount),
        "deadline": str(deadline) if deadline else None
    }

    response = (
        _client()
        .table("savings_goals")
        .insert(record)
        .execute()
    )
    return _first(response)


def get_savings_goals(user_id=None):
    query = _client().table("savings_goals").select("*")

    if user_id is not None:
        query = query.eq("user_id", user_id)

    response = query.order("created_at", desc=True).execute()
    return response.data or []


def update_savings_goal(goal_id, current_amount, user_id=None):
    query = (
        _client()
        .table("savings_goals")
        .update({"current_amount": _number(current_amount)})
        .eq("id", goal_id)
    )

    if user_id is not None:
        query = query.eq("user_id", user_id)

    response = query.execute()
    return response.data or []


def delete_savings_goal(goal_id, user_id=None):
    query = (
        _client()
        .table("savings_goals")
        .delete()
        .eq("id", goal_id)
    )

    if user_id is not None:
        query = query.eq("user_id", user_id)

    response = query.execute()
    return response.data or []


# =========================================================
# 7. INTEREST RATE MANAGEMENT
# =========================================================

def add_interest_rate(
    bank_name,
    term_months,
    interest_rate,
    note=""
):
    """Thêm mới hoặc cập nhật lãi suất theo ngân hàng và kỳ hạn."""

    record = {
        "bank_name": bank_name,
        "term_months": int(term_months),
        "interest_rate": _number(interest_rate),
        "note": note or "",
        "updated_at": datetime.now(timezone.utc).isoformat()
    }

    response = (
        _client()
        .table("interest_rates")
        .upsert(
            record,
            on_conflict="bank_name,term_months"
        )
        .execute()
    )
    return _first(response)


def get_interest_rates():
    response = (
        _client()
        .table("interest_rates")
        .select("*")
        .order("bank_name")
        .order("term_months")
        .execute()
    )
    return response.data or []


def delete_interest_rate(rate_id):
    response = (
        _client()
        .table("interest_rates")
        .delete()
        .eq("id", rate_id)
        .execute()
    )
    return response.data or []


# =========================================================
# 8. APPLICATION SETTINGS
# =========================================================

def set_setting(setting_key, setting_value):
    record = {
        "setting_key": setting_key,
        "setting_value": str(setting_value)
    }

    response = (
        _client()
        .table("settings")
        .upsert(record, on_conflict="setting_key")
        .execute()
    )
    return _first(response)


def get_setting(setting_key, default=None):
    response = (
        _client()
        .table("settings")
        .select("setting_value")
        .eq("setting_key", setting_key)
        .limit(1)
        .execute()
    )

    item = _first(response)

    if not item:
        return default

    return item.get("setting_value", default)


# =========================================================
# 9. ADMIN DATABASE STATISTICS
# =========================================================

def get_database_statistics():
    """Thống kê số bản ghi trong các bảng."""

    tables = [
        "users",
        "calculations",
        "savings_goals",
        "interest_rates",
        "settings"
    ]

    statistics = {}

    for table_name in tables:
        response = (
            _client()
            .table(table_name)
            .select("id")
            .execute()
        )
        statistics[table_name] = len(response.data or [])

    return statistics


def get_database_counts():
    """Tên hàm tương thích với trang Admin."""
    return get_database_statistics()
