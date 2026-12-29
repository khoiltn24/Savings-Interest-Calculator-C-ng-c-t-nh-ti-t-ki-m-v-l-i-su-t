
import streamlit as st
import re
import os
import hmac
import hashlib
import secrets

from database import (
    get_user_by_username,
    get_user_by_id,
    create_user_record,
)


# =====================================================
# 1. PASSWORD SECURITY
# =====================================================

def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)

    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        200000
    )

    return f"{salt}${hashed.hex()}"


def verify_password(password, stored_hash):
    try:
        salt, expected_hash = stored_hash.split("$", 1)

        actual_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            200000
        ).hex()

        return hmac.compare_digest(actual_hash, expected_hash)

    except (ValueError, AttributeError):
        return False


# =====================================================
# 2. VALIDATION
# =====================================================

def validate_username(username):
    username = username.strip()

    if not 4 <= len(username) <= 30:
        return False, "Tên đăng nhập phải có từ 4 đến 30 ký tự."

    if not re.fullmatch(r"[A-Za-z0-9_]+", username):
        return False, "Chỉ sử dụng chữ không dấu, số và dấu gạch dưới."

    return True, ""


def validate_password(password):
    if len(password) < 8:
        return False, "Mật khẩu phải có ít nhất 8 ký tự."

    if not re.search(r"[A-Za-z]", password):
        return False, "Mật khẩu cần có ít nhất một chữ cái."

    if not re.search(r"[0-9]", password):
        return False, "Mật khẩu cần có ít nhất một chữ số."

    return True, ""


# =====================================================
# 3. REGISTER
# =====================================================

def create_user(username, password, role="user"):
    username = username.strip()

    valid, message = validate_username(username)
    if not valid:
        return False, message

    valid, message = validate_password(password)
    if not valid:
        return False, message

    if get_user_by_username(username):
        return False, "Tên đăng nhập đã được sử dụng."

    try:
        # Tài khoản đầu tiên là Admin.
        # Những tài khoản sau luôn là User.
        from database import get_all_users

        first_user = len(get_all_users()) == 0
        assigned_role = "admin" if first_user else "user"

        create_user_record(
            username=username,
            password_hash=hash_password(password),
            role=assigned_role
        )

        if assigned_role == "admin":
            return True, "Đăng ký thành công! Bạn là Admin đầu tiên của FinSave."

        return True, "Đăng ký thành công! Bạn có thể đăng nhập."

    except Exception as e:
        return False, f"Không thể tạo tài khoản: {e}"


# =====================================================
# 4. LOGIN
# =====================================================

def authenticate_user(username, password):
    username = username.strip()

    if not username or not password:
        return False, "Vui lòng nhập đầy đủ thông tin."

    user = get_user_by_username(username)

    if not user or not verify_password(
        password,
        user.get("password_hash", "")
    ):
        return False, "Tên đăng nhập hoặc mật khẩu không chính xác."

    user_data = {
        "id": user["id"],
        "username": user["username"],
        "role": user.get("role", "user")
    }

    st.session_state["user"] = user_data

    return True, "Đăng nhập thành công!"


# =====================================================
# 5. USER SESSION
# =====================================================

def get_current_user():
    return st.session_state.get("user")


def is_logged_in():
    return get_current_user() is not None


def get_user_by_id_safe(user_id):
    return get_user_by_id(user_id)


def get_user_by_id_local(user_id):
    return get_user_by_id(user_id)


# Tương thích với các file cũ.
def get_user_by_id_function(user_id):
    return get_user_by_id(user_id)


# =====================================================
# 6. PERMISSIONS
# =====================================================

def is_admin():
    user = get_current_user()

    if not user:
        return False

    # Kiểm tra lại quyền từ kho dữ liệu.
    latest_user = get_user_by_id(user["id"])

    if not latest_user:
        return False

    if latest_user.get("role") != user.get("role"):
        st.session_state["user"]["role"] = latest_user.get("role")

    return latest_user.get("role") == "admin"


def require_login():
    if not is_logged_in():
        st.warning("Vui lòng đăng nhập để tiếp tục.")
        st.stop()


def require_admin():
    require_login()

    if not is_admin():
        st.error("Bạn không có quyền truy cập trang Admin.")
        st.stop()


# =====================================================
# 7. LOGOUT
# =====================================================

def logout():
    st.session_state.pop("user", None)
    st.rerun()


# =====================================================
# 8. ADMIN INITIALIZATION
# =====================================================

def create_admin_from_secrets():
    """
    Tương thích với FinSave.py cũ.
    Không cần Streamlit Secrets hoặc database.
    Admin đầu tiên được tạo khi đăng ký.
    """
    return True


# =====================================================
# 9. AUTHENTICATION PAGE
# =====================================================

def show_auth_page():

    st.title("🔐 Tài khoản FinSave")

    login_tab, register_tab = st.tabs([
        "Đăng nhập",
        "Đăng ký"
    ])

    # ---------------- LOGIN ----------------

    with login_tab:

        st.subheader("Đăng nhập")

        with st.form("finsave_login_form"):

            username = st.text_input(
                "Tên đăng nhập",
                key="login_username"
            )

            password = st.text_input(
                "Mật khẩu",
                type="password",
                key="login_password"
            )

            submitted = st.form_submit_button(
                "Đăng nhập",
                use_container_width=True
            )

            if submitted:
                success, message = authenticate_user(
                    username,
                    password
                )

                if success:
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)

    # ---------------- REGISTER ----------------

    with register_tab:

        st.subheader("Đăng ký tài khoản")

        with st.form("finsave_register_form"):

            new_username = st.text_input(
                "Tên đăng nhập",
                key="register_username"
            )

            new_password = st.text_input(
                "Mật khẩu",
                type="password",
                key="register_password"
            )

            confirm_password = st.text_input(
                "Xác nhận mật khẩu",
                type="password",
                key="register_confirm"
            )

            submitted = st.form_submit_button(
                "Tạo tài khoản",
                use_container_width=True
            )

            if submitted:

                if new_password != confirm_password:
                    st.error("Mật khẩu xác nhận không khớp.")

                else:
                    success, message = create_user(
                        new_username,
                        new_password
                    )

                    if success:
                        st.success(message)
                    else:
                        st.error(message)
