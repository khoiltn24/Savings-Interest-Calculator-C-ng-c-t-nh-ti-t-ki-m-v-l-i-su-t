
import streamlit as st
from supabase import create_client
from datetime import datetime, timezone


# =====================================================
# 1. SUPABASE CONNECTION
# =====================================================

@st.cache_resource
def get_supabase_client():
    """
    Kết nối Supabase bằng URL và Publishable Key
    được lưu trong Streamlit Secrets.
    """

    try:
        # Lấy thông tin từ Streamlit Secrets
        url = st.secrets["rfwwcmvbxzlazewpuvtt"]
        key = st.secrets["sb_publishable_oh7SUARLLnT_YHCimHRZCQ_p4EEcJ5h"]

        # Kiểm tra cấu hình
        if not url or not key:
            raise ValueError(
                "SUPABASE_URL hoặc SUPABASE_PUBLISHABLE_KEY đang bị trống."
            )

        # Kết nối Supabase
        client = create_client(url, key)

        return client

    except KeyError as e:
        raise RuntimeError(
            f"Không tìm thấy biến cấu hình trong Secrets: {e}"
        )

    except Exception as e:
        raise RuntimeError(
            f"Không thể kết nối Supabase: {e}"
        )


# Hàm tương thích với auth.py
def get_supabase():
    return get_supabase_client()



# =====================================================
# 2. INITIALIZE DATABASE
# =====================================================

def init_db():
    """
    Supabase sử dụng PostgreSQL.
    Các bảng được tạo trong Supabase SQL Editor,
    không tạo bảng bằng Python như SQLite.
    """

    try:
        return get_supabase_client()

    except Exception as e:
        raise RuntimeError(
            f"Lỗi khởi tạo Supabase: {e}"
        )


# =====================================================
# 3. USER FUNCTIONS
# =====================================================

def get_user_profile(user_id):

    supabase = get_supabase_client()

    try:
        result = (
            supabase.table("profiles")
            .select("*")
            .eq("id", str(user_id))
            .maybe_single()
            .execute()
        )

        return result.data

    except Exception:
        return None


def get_all_users():

    supabase = get_supabase_client()

    try:
        result = (
            supabase.table("profiles")
            .select("*")
            .order("created_at", desc=True)
            .execute()
        )

        return result.data or []

    except Exception:
        return []


def update_user_role(user_id, role):

    if role not in ["admin", "user"]:
        return False

    supabase = get_supabase_client()

    try:
        supabase.table("profiles").update({
            "role": role
        }).eq("id", str(user_id)).execute()

        return True

    except Exception:
        return False


# =====================================================
# 4. CALCULATION FUNCTIONS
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

    supabase = get_supabase_client()

    try:

        data = {
            "user_id": str(user_id) if user_id else None,
            "calculation_type": str(calculation_type),
            "principal": float(principal),
            "interest_rate": float(interest_rate),
            "duration": float(duration),
            "interest": float(interest),
            "future_value": float(future_value),
            "created_at": datetime.now(timezone.utc).isoformat()
        }

        result = (
            supabase.table("calculations")
            .insert(data)
            .execute()
        )

        return bool(result.data)

    except Exception as e:
        st.error(f"Không thể lưu kết quả: {e}")
        return False


def get_user_calculations(user_id, limit=None):

    supabase = get_supabase_client()

    try:

        query = (
            supabase.table("calculations")
            .select("*")
            .eq("user_id", str(user_id))
            .order("created_at", desc=True)
        )

        if limit:
            query = query.limit(int(limit))

        result = query.execute()

        return result.data or []

    except Exception:
        return []


def get_recent_calculations(limit=5, user_id=None):

    supabase = get_supabase_client()

    try:

        query = (
            supabase.table("calculations")
            .select("*")
            .order("created_at", desc=True)
        )

        if user_id is not None:
            query = query.eq("user_id", str(user_id))

        result = query.limit(int(limit)).execute()

        return result.data or []

    except Exception:
        return []


def delete_calculation(calculation_id, user_id=None):

    supabase = get_supabase_client()

    try:

        query = (
            supabase.table("calculations")
            .delete()
            .eq("id", calculation_id)
        )

        if user_id is not None:
            query = query.eq("user_id", str(user_id))

        query.execute()

        return True

    except Exception:
        return False


def delete_all_calculations(user_id):

    supabase = get_supabase_client()

    try:

        supabase.table("calculations").delete().eq(
            "user_id", str(user_id)
        ).execute()

        return True

    except Exception:
        return False


# =====================================================
# 5. DASHBOARD STATISTICS
# =====================================================

def get_dashboard_summary(user_id=None):

    supabase = get_supabase_client()

    try:

        query = supabase.table("calculations").select("*")

        if user_id is not None:
            query = query.eq("user_id", str(user_id))

        result = query.execute()

        records = result.data or []

        total_calculations = len(records)

        total_principal = sum(
            float(x.get("principal") or 0)
            for x in records
        )

        total_interest = sum(
            float(x.get("interest") or 0)
            for x in records
        )

        total_future_value = sum(
            float(x.get("future_value") or 0)
            for x in records
        )

        return {
            "total_calculations": total_calculations,
            "total_principal": total_principal,
            "total_interest": total_interest,
            "total_future_value": total_future_value
        }

    except Exception as e:

        return {
            "total_calculations": 0,
            "total_principal": 0,
            "total_interest": 0,
            "total_future_value": 0
        }


# =====================================================
# 6. SAVINGS GOALS
# =====================================================

def add_savings_goal(
    user_id,
    goal_name,
    target_amount,
    current_amount,
    deadline
):

    supabase = get_supabase_client()

    try:

        data = {
            "user_id": str(user_id),
            "goal_name": str(goal_name),
            "target_amount": float(target_amount),
            "current_amount": float(current_amount),
            "deadline": str(deadline)
        }

        result = (
            supabase.table("savings_goals")
            .insert(data)
            .execute()
        )

        return bool(result.data)

    except Exception as e:
        st.error(f"Không thể tạo mục tiêu: {e}")
        return False


def get_savings_goals(user_id=None):

    supabase = get_supabase_client()

    try:

        query = (
            supabase.table("savings_goals")
            .select("*")
            .order("created_at", desc=True)
        )

        if user_id is not None:
            query = query.eq("user_id", str(user_id))

        result = query.execute()

        return result.data or []

    except Exception:
        return []


def update_savings_goal(
    goal_id,
    current_amount,
    user_id
):

    supabase = get_supabase_client()

    try:

        supabase.table("savings_goals").update({
            "current_amount": float(current_amount)
        }).eq(
            "id", goal_id
        ).eq(
            "user_id", str(user_id)
        ).execute()

        return True

    except Exception as e:
        st.error(f"Không thể cập nhật mục tiêu: {e}")
        return False


def delete_savings_goal(goal_id, user_id):

    supabase = get_supabase_client()

    try:

        supabase.table("savings_goals").delete().eq(
            "id", goal_id
        ).eq(
            "user_id", str(user_id)
        ).execute()

        return True

    except Exception as e:
        st.error(f"Không thể xóa mục tiêu: {e}")
        return False


# =====================================================
# 7. INTEREST RATE FUNCTIONS
# =====================================================

def add_interest_rate(
    bank_name,
    term_months,
    interest_rate,
    note=""
):

    supabase = get_supabase_client()

    try:

        data = {
            "bank_name": str(bank_name),
            "term_months": int(term_months),
            "interest_rate": float(interest_rate),
            "note": str(note),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }

        result = (
            supabase.table("interest_rates")
            .upsert(
                data,
                on_conflict="bank_name,term_months"
            )
            .execute()
        )

        return bool(result.data)

    except Exception as e:
        st.error(f"Không thể cập nhật lãi suất: {e}")
        return False


def get_interest_rates():

    supabase = get_supabase_client()

    try:

        result = (
            supabase.table("interest_rates")
            .select("*")
            .order("bank_name")
            .execute()
        )

        return result.data or []

    except Exception:
        return []


def delete_interest_rate(rate_id):

    supabase = get_supabase_client()

    try:

        supabase.table("interest_rates").delete().eq(
            "id", rate_id
        ).execute()

        return True

    except Exception:
        return False


# =====================================================
# 8. SETTINGS
# =====================================================

def set_setting(setting_key, setting_value):

    supabase = get_supabase_client()

    try:

        supabase.table("settings").upsert({
            "setting_key": str(setting_key),
            "setting_value": str(setting_value)
        }, on_conflict="setting_key").execute()

        return True

    except Exception:
        return False


def get_setting(setting_key, default=None):

    supabase = get_supabase_client()

    try:

        result = (
            supabase.table("settings")
            .select("setting_value")
            .eq("setting_key", str(setting_key))
            .maybe_single()
            .execute()
        )

        if result.data:
            return result.data.get("setting_value")

        return default

    except Exception:
        return default


# =====================================================
# 9. ADMIN STATISTICS
# =====================================================

def get_database_statistics():

    supabase = get_supabase_client()

    tables = [
        "profiles",
        "calculations",
        "savings_goals",
        "interest_rates",
        "settings"
    ]

    statistics = {}

    for table in tables:

        try:

            result = (
                supabase.table(table)
                .select("*", count="exact")
                .limit(0)
                .execute()
            )

            statistics[table] = result.count or 0

        except Exception:

            statistics[table] = 0

    return statistics


def get_calculation_statistics():

    supabase = get_supabase_client()

    try:

        result = (
            supabase.table("calculations")
            .select("*")
            .execute()
        )

        records = result.data or []

        statistics = {}

        for item in records:

            calculation_type = item.get(
                "calculation_type",
                "other"
            )

            statistics[calculation_type] = (
                statistics.get(calculation_type, 0) + 1
            )

        return statistics

    except Exception:
        return {}


# =====================================================
# 10. HEALTH CHECK
# =====================================================

def test_supabase_connection():

    try:

        supabase = get_supabase_client()

        result = (
            supabase.table("profiles")
            .select("id")
            .limit(1)
            .execute()
        )

        return True, "Kết nối Supabase thành công."

    except Exception as e:

        return False, str(e)
