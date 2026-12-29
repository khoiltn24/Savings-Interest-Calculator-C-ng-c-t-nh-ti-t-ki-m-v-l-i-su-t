
import json
import os
import threading
from datetime import datetime

# =====================================================
# 1. LOCAL JSON STORAGE
# =====================================================

DATA_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    ".finsave_data.json"
)

_lock = threading.RLock()


def _empty_data():
    return {
        "users": [],
        "calculations": [],
        "savings_goals": [],
        "interest_rates": [],
        "settings": {},
        "next_user_id": 1,
        "next_calculation_id": 1,
        "next_goal_id": 1,
        "next_rate_id": 1
    }


def _load_data():
    with _lock:
        if not os.path.exists(DATA_FILE):
            return _empty_data()

        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)

            defaults = _empty_data()
            defaults.update(data)
            return defaults

        except (json.JSONDecodeError, OSError):
            return _empty_data()


def _save_data(data):
    with _lock:
        temp_file = DATA_FILE + ".tmp"

        with open(temp_file, "w", encoding="utf-8") as f:
            json.dump(
                data,
                f,
                ensure_ascii=False,
                indent=4
            )

        os.replace(temp_file, DATA_FILE)


def init_db():
    """Khởi tạo kho dữ liệu JSON cục bộ."""
    with _lock:
        if not os.path.exists(DATA_FILE):
            _save_data(_empty_data())
    return True


def _next_id(data, key):
    value = int(data.get(key, 1))
    data[key] = value + 1
    return value


def _number(value):
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def _now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


# =====================================================
# 2. USER MANAGEMENT
# =====================================================

def get_user_by_id(user_id):
    data = _load_data()

    for user in data["users"]:
        if str(user["id"]) == str(user_id):
            return user.copy()

    return None


def get_user_by_username(username):
    data = _load_data()
    username = username.strip().lower()

    for user in data["users"]:
        if user["username"].lower() == username:
            return user.copy()

    return None


def create_user_record(username, password_hash, role="user"):
    data = _load_data()

    if get_user_by_username(username):
        raise ValueError("Tên đăng nhập đã tồn tại.")

    user = {
        "id": _next_id(data, "next_user_id"),
        "username": username.strip(),
        "password_hash": password_hash,
        "role": role,
        "created_at": _now()
    }

    data["users"].append(user)
    _save_data(data)

    return user.copy()


def get_all_users():
    data = _load_data()

    return [
        {
            "id": u["id"],
            "username": u["username"],
            "role": u["role"],
            "created_at": u.get("created_at")
        }
        for u in data["users"]
    ]


def update_user_role(user_id, role):
    if role not in ("user", "admin"):
        raise ValueError("Vai trò không hợp lệ.")

    data = _load_data()

    for user in data["users"]:
        if str(user["id"]) == str(user_id):
            user["role"] = role
            _save_data(data)
            return user.copy()

    return None


def delete_user(user_id):
    data = _load_data()

    data["users"] = [
        u for u in data["users"]
        if str(u["id"]) != str(user_id)
    ]

    data["calculations"] = [
        x for x in data["calculations"]
        if str(x.get("user_id")) != str(user_id)
    ]

    data["savings_goals"] = [
        x for x in data["savings_goals"]
        if str(x.get("user_id")) != str(user_id)
    ]

    _save_data(data)
    return True


# =====================================================
# 3. CALCULATION HISTORY
# =====================================================

def save_calculation(
    user_id=None,
    calculation_type="",
    principal=0,
    interest_rate=0,
    duration=0,
    interest=0,
    future_value=0,
    **kwargs
):
    data = _load_data()

    record = {
        "id": _next_id(data, "next_calculation_id"),
        "user_id": user_id,
        "calculation_type": calculation_type,
        "principal": _number(principal),
        "interest_rate": _number(interest_rate),
        "duration": _number(duration),
        "interest": _number(interest),
        "future_value": _number(future_value),
        "created_at": _now()
    }

    record.update(kwargs)

    data["calculations"].append(record)
    _save_data(data)

    return record.copy()


def get_calculations(user_id=None):
    data = _load_data()
    records = data["calculations"]

    if user_id is not None:
        records = [
            x for x in records
            if str(x.get("user_id")) == str(user_id)
        ]

    return sorted(
        records,
        key=lambda x: x.get("created_at", ""),
        reverse=True
    )


def get_recent_calculations(limit=5, user_id=None):
    return get_calculations(user_id)[:limit]


def delete_calculation(calculation_id, user_id=None):
    data = _load_data()

    before = len(data["calculations"])

    data["calculations"] = [
        x for x in data["calculations"]
        if not (
            str(x["id"]) == str(calculation_id)
            and (
                user_id is None
                or str(x.get("user_id")) == str(user_id)
            )
        )
    ]

    _save_data(data)
    return len(data["calculations"]) < before


def delete_all_calculations(user_id):
    data = _load_data()

    data["calculations"] = [
        x for x in data["calculations"]
        if str(x.get("user_id")) != str(user_id)
    ]

    _save_data(data)
    return True


# =====================================================
# 4. DASHBOARD STATISTICS
# =====================================================

def get_dashboard_summary(user_id=None):
    records = get_calculations(user_id)

    total_calculations = len(records)
    total_principal = sum(_number(x.get("principal")) for x in records)
    total_interest = sum(_number(x.get("interest")) for x in records)
    total_future_value = sum(_number(x.get("future_value")) for x in records)

    return {
        "total_calculations": total_calculations,
        "total_principal": total_principal,
        "total_interest": total_interest,
        "total_future_value": total_future_value,
        "calculations": total_calculations,
        "principal": total_principal,
        "interest": total_interest,
        "future_value": total_future_value
    }


# =====================================================
# 5. SAVINGS GOALS
# =====================================================

def add_savings_goal(
    user_id,
    goal_name,
    target_amount,
    current_amount=0,
    deadline=None
):
    data = _load_data()

    goal = {
        "id": _next_id(data, "next_goal_id"),
        "user_id": user_id,
        "goal_name": goal_name,
        "target_amount": _number(target_amount),
        "current_amount": _number(current_amount),
        "deadline": str(deadline) if deadline else None,
        "created_at": _now()
    }

    data["savings_goals"].append(goal)
    _save_data(data)

    return goal.copy()


def get_savings_goals(user_id=None):
    data = _load_data()
    goals = data["savings_goals"]

    if user_id is not None:
        goals = [
            x for x in goals
            if str(x.get("user_id")) == str(user_id)
        ]

    return sorted(
        goals,
        key=lambda x: x.get("created_at", ""),
        reverse=True
    )


def update_savings_goal(goal_id, current_amount, user_id=None):
    data = _load_data()

    for goal in data["savings_goals"]:
        if str(goal["id"]) == str(goal_id):
            if user_id is not None and str(goal["user_id"]) != str(user_id):
                return None

            goal["current_amount"] = _number(current_amount)
            _save_data(data)
            return goal.copy()

    return None


def delete_savings_goal(goal_id, user_id=None):
    data = _load_data()

    before = len(data["savings_goals"])

    data["savings_goals"] = [
        x for x in data["savings_goals"]
        if not (
            str(x["id"]) == str(goal_id)
            and (
                user_id is None
                or str(x["user_id"]) == str(user_id)
            )
        )
    ]

    _save_data(data)
    return len(data["savings_goals"]) < before


# =====================================================
# 6. INTEREST RATE MANAGEMENT
# =====================================================

def add_interest_rate(bank_name, term_months, interest_rate, note=""):
    data = _load_data()

    for rate in data["interest_rates"]:
        if (
            rate["bank_name"].lower() == bank_name.lower()
            and int(rate["term_months"]) == int(term_months)
        ):
            rate["interest_rate"] = _number(interest_rate)
            rate["note"] = note
            rate["updated_at"] = _now()
            _save_data(data)
            return rate.copy()

    rate = {
        "id": _next_id(data, "next_rate_id"),
        "bank_name": bank_name,
        "term_months": int(term_months),
        "interest_rate": _number(interest_rate),
        "note": note,
        "updated_at": _now()
    }

    data["interest_rates"].append(rate)
    _save_data(data)

    return rate.copy()


def get_interest_rates():
    data = _load_data()

    return sorted(
        data["interest_rates"],
        key=lambda x: (x["bank_name"], x["term_months"])
    )


def delete_interest_rate(rate_id):
    data = _load_data()

    before = len(data["interest_rates"])

    data["interest_rates"] = [
        x for x in data["interest_rates"]
        if str(x["id"]) != str(rate_id)
    ]

    _save_data(data)
    return len(data["interest_rates"]) < before


# =====================================================
# 7. SETTINGS
# =====================================================

def set_setting(setting_key, setting_value):
    data = _load_data()
    data["settings"][setting_key] = setting_value
    _save_data(data)
    return True


def get_setting(setting_key, default=None):
    data = _load_data()
    return data["settings"].get(setting_key, default)


# =====================================================
# 8. ADMIN STATISTICS
# =====================================================

def get_database_statistics():
    data = _load_data()

    return {
        "users": len(data["users"]),
        "calculations": len(data["calculations"]),
        "savings_goals": len(data["savings_goals"]),
        "interest_rates": len(data["interest_rates"]),
        "settings": len(data["settings"])
    }


def get_database_counts():
    return get_database_statistics()
