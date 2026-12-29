
import os
from datetime import datetime, date

import streamlit as st
from supabase import create_client


# =====================================================
# 1. SUPABASE CONNECTION
# =====================================================

@st.cache_resource
def get_supabase_client():
    """
    Create and cache a Supabase client.
    Read credentials from Streamlit Secrets or environment.
    """

    try:
        supabase_url = st.secrets.get(
            "SUPABASE_URL",
            os.getenv("SUPABASE_URL", "")
        )

        supabase_key = st.secrets.get(
            "SUPABASE_PUBLISHABLE_KEY",
            os.getenv("SUPABASE_PUBLISHABLE_KEY", "")
        )

        # Support older anon-key configuration
        if not supabase_key:
            supabase_key = st.secrets.get(
                "SUPABASE_KEY",
                os.getenv("SUPABASE_KEY", "")
            )

        if not supabase_url or not supabase_key:
            raise ValueError(
                "Thiếu SUPABASE_URL hoặc SUPABASE_PUBLISHABLE_KEY."
            )

        return create_client(supabase_url, supabase_key)

    except Exception as e:
        raise RuntimeError(
            f"Không thể kết nối Supabase: {e}"
        )


def init_db():
    """
    Supabase tables are created in SQL Editor.
    This function checks whether the connection is available.
    """
    return get_supabase_client()


# =====================================================
# 2. HELPER FUNCTIONS
# =====================================================

def _client():
    return get_supabase_client()


def _to_float(value):
    try:
        return float(value or 0)
    except (ValueError, TypeError):
        return 0.0


def _check_user_id(user_id):
    if not user_id:
        raise ValueError(
            "Không xác định được tài khoản người dùng."
        )


# =====================================================
# 3. DASHBOARD SUMMARY
# =====================================================

def get_dashboard_summary(user_id=None):
    """
    Get calculation statistics.
    Pass user_id to retrieve only that user's data.
    """

    query = _client().table("calculations").select("*")

    if user_id:
        query = query.eq("user_id", str(user_id))

    records = query.execute().data or []

    total_calculations = len(records)

    total_principal = sum(
        _to_float(row.get("principal"))
        for row in records
    )

    total_interest = sum(
        _to_float(row.get("interest"))
        for row in records
    )

    total_future_value = sum(
        _to_float(row.get("future_value"))
        for row in records
    )

    return {
        "total_calculations": total_calculations,
        "total_principal": total_principal,
        "total_interest": total_interest,
        "total_future_value": total_future_value
    }


# =====================================================
# 4. RECENT CALCULATIONS
# =====================================================

def get_recent_calculations(limit=5, user_id=None):
    query = (
        _client()
        .table("calculations")
        .select("*")
    )

    if user_id:
        query = query.eq("user_id", str(user_id))

    response = (
        query
        .order("created_at", desc=True)
        .limit(int(limit))
        .execute()
    )

    return response.data or []


# =====================================================
# 5. SAVE CALCULATION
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
    _check_user_id(user_id)

    data = {
        "user_id": str(user_id),
        "calculation_type": str(calculation_type),
        "principal": _to_float(principal),
        "interest_rate": _to_float(interest_rate),
        "duration": _to_float(duration),
        "interest": _to_float(interest),
        "future_value": _to_float(future_value),
        "created_at": datetime.now().astimezone().isoformat()
    }

    return (
        _client()
        .table("calculations")
        .insert(data)
        .execute()
    )


# =====================================================
# 6. SAVINGS GOALS
# =====================================================

def add_savings_goal(
    user_id,
    goal_name,
    target_amount,
    current_amount=0,
    deadline=None
):
    _check_user_id(user_id)

    data = {
        "user_id": str(user_id),
        "goal_name": str(goal_name),
        "target_amount": _to_float(target_amount),
        "current_amount": _to_float(current_amount),
        "deadline": (
            deadline.isoformat()
            if isinstance(deadline, date)
            else deadline
        )
    }

    return (
        _client()
        .table("savings_goals")
        .insert(data)
        .execute()
    )


def get_savings_goals(user_id=None):
    _check_user_id(user_id)

    response = (
        _client()
        .table("savings_goals")
        .select("*")
        .eq("user_id", str(user_id))
        .order("created_at", desc=True)
        .execute()
    )

    return response.data or []


def update_savings_goal(
    goal_id,
    current_amount,
    user_id
):
    _check_user_id(user_id)

    return (
        _client()
        .table("savings_goals")
        .update({
            "current_amount": _to_float(current_amount)
        })
        .eq("id", int(goal_id))
        .eq("user_id", str(user_id))
        .execute()
    )


def delete_savings_goal(goal_id, user_id):
    _check_user_id(user_id)

    return (
        _client()
        .table("savings_goals")
        .delete()
        .eq("id", int(goal_id))
        .eq("user_id", str(user_id))
        .execute()
    )


# =====================================================
# 7. INTEREST RATES
# =====================================================

def add_interest_rate(
    bank_name,
    term_months,
    interest_rate,
    note=""
):
    data = {
        "bank_name": str(bank_name).strip(),
        "term_months": int(term_months),
        "interest_rate": _to_float(interest_rate),
        "note": str(note),
        "updated_at": datetime.now().astimezone().isoformat()
    }

    return (
        _client()
        .table("interest_rates")
        .upsert(
            data,
            on_conflict="bank_name,term_months"
        )
        .execute()
    )


def get_interest_rates():
    response = (
        _client()
        .table("interest_rates")
        .select("*")
        .order("bank_name")
        .execute()
    )

    return response.data or []


def delete_interest_rate(rate_id):
    return (
        _client()
        .table("interest_rates")
        .delete()
        .eq("id", int(rate_id))
        .execute()
    )


# =====================================================
# 8. DELETE CALCULATION
# =====================================================

def delete_calculation(calculation_id, user_id):
    _check_user_id(user_id)

    return (
        _client()
        .table("calculations")
        .delete()
        .eq("id", int(calculation_id))
        .eq("user_id", str(user_id))
        .execute()
    )


# =====================================================
# 9. DATABASE STATISTICS
# =====================================================

def get_database_statistics():
    client = _client()

    tables = [
        "profiles",
        "calculations",
        "savings_goals",
        "interest_rates"
    ]

    statistics = {}

    for table_name in tables:
        response = (
            client
            .table(table_name)
            .select("id")
            .execute()
        )

        statistics[table_name] = len(response.data or [])

    return statistics


# =====================================================
# SUPABASE CONNECTION
# =====================================================

import streamlit as st
from supabase import create_client


@st.cache_resource
def get_supabase():

    try:
        supabase_url = st.secrets["SUPABASE_URL"]
        supabase_key = st.secrets["SUPABASE_KEY"]

        if not supabase_url or not supabase_key:
            raise ValueError("Thiếu thông tin Supabase.")

        client = create_client(
            supabase_url,
            supabase_key
        )

        return client

    except Exception as e:
        raise RuntimeError(
            f"Không thể kết nối Supabase: {e}"
        )

