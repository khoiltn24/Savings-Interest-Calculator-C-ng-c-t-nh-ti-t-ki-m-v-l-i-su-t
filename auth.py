
import streamlit as st
import re
from supabase import create_client

from database import get_supabase, get_user_profile


# =====================================================
# 1. SUPABASE AUTH CLIENT
# =====================================================

def get_auth_client():
    """
    Lấy Supabase client dùng cho xác thực.
    """

    return get_supabase()


# =====================================================
# 2. USER VALIDATION
# =====================================================

def validate_username(username):
    username = username.strip()

    if len(username) < 4 or len(username) > 30:
        return False, "Tên đăng nhập phải có từ 4 đến 30 ký tự."

    if not re.fullmatch(r"[A-Za-z0-9_]+", username):
        return False, "Tên đăng nhập chỉ được chứa chữ, số và dấu gạch dưới."

    return True, ""


def validate_password(password):
    if len(password) < 8:
        return False, "Mật khẩu phải có ít nhất 8 ký tự."

    if not re.search(r"[A-Za-z]", password):
        return False, "Mật khẩu phải có ít nhất một chữ cái."

    if not re.search(r"[0-9]", password):
        return False, "Mật khẩu phải có ít nhất một chữ số."

    return True, ""


def username_to_email(username):
    """
    Chuyển username thành email nội bộ để Supabase Auth
    có thể xác thực bằng username và password.

    Ví dụ: khoi -> khoi@finsave.local
    """

    return f"{username.strip().lower()}@finsave.local"


# =====================================================
# 3. REGISTER USER
# =====================================================

def create_user(username, password, role="user"):
    """
    Tạo tài khoản người dùng bằng Supabase Auth.

    Người đăng ký luôn được cấp quyền user.
    Không cho phép tự đăng ký tài khoản admin.
    """

    username = username.strip()

    valid, message = validate_username(username)

    if not valid:
        return False, message

    valid, message = validate_password(password)

    if not valid:
        return False, message

    if role != "user":
        return False, "Không được phép tự đăng ký tài khoản Admin."

    try:
        client = get_auth_client()

        response = client.auth.sign_up({
            "email": username_to_email(username),
            "password": password,
            "options": {
                "data": {
                    "username": username,
                    "role": "user"
                }
            }
        })

        if not response.user:
            return False, "Không thể tạo tài khoản."

        return True, "Đăng ký thành công! Bạn có thể đăng nhập."

    except Exception as e:
        error = str(e).lower()

        if "already registered" in error or "already exists" in error:
            return False, "Tên đăng nhập đã được sử dụng."

        return False, f"Đăng ký thất bại: {e}"


# =====================================================
# 4. LOGIN USER
# =====================================================

def authenticate_user(username, password):
    """
    Đăng nhập thông qua Supabase Authentication.
    """

    username = username.strip()

    if not username or not password:
        return False, "Vui lòng nhập đầy đủ thông tin."

    try:
        client = get_auth_client()

        response = client.auth.sign_in_with_password({
            "email": username_to_email(username),
            "password": password
        })

        if not response.user or not response.session:
            return False, "Tên đăng nhập hoặc mật khẩu không đúng."

        user_id = str(response.user.id)

        profile = get_user_profile(user_id)

        if not profile:
            return False, (
                "Đăng nhập thành công nhưng chưa tìm thấy hồ sơ người dùng. "
                "Hãy kiểm tra trigger tạo profile trong Supabase."
            )

        user_data = {
            "id": user_id,
            "username": profile.get("username", username),
            "role": profile.get("role", "user"),
            "email": response.user.email
        }

        st.session_state["user"] = user_data
        st.session_state["supabase_access_token"] = (
            response.session.access_token
        )
        st.session_state["supabase_refresh_token"] = (
            response.session.refresh_token
        )

        return True, "Đăng nhập thành công!"

    except Exception:
        return False, "Đăng nhập thất bại. Hãy kiểm tra tên đăng nhập và mật khẩu."


# =====================================================
# 5. GET USER
# =====================================================

def get_user_by_id(user_id):
    try:
        return get_user_profile(str(user_id))
    except Exception:
        return None


def get_current_user():
    """
    Lấy thông tin người dùng đang đăng nhập.
    """

    return st.session_state.get("user")


def is_logged_in():
    return st.session_state.get("user") is not None


# =====================================================
# 6. ROLE PERMISSION
# =====================================================

def is_admin():
    user = get_current_user()

    if not user:
        return False

    return user.get("role") == "admin"


def require_login():
    if not is_logged_in():
        st.warning("Vui lòng đăng nhập để sử dụng chức năng này.")
        st.stop()


def require_admin():
    require_login()

    if not is_admin():
        st.error("Bạn không có quyền truy cập trang quản trị.")
        st.stop()


# =====================================================
# 7. LOGOUT
# =====================================================

def logout():
    try:
        client = get_auth_client()
        client.auth.sign_out()
    except Exception:
        pass

    st.session_state.pop("user", None)
    st.session_state.pop("supabase_access_token", None)
    st.session_state.pop("supabase_refresh_token", None)

    st.rerun()


# =====================================================
# 8. ADMIN INITIALIZATION
# =====================================================

def create_admin_from_secrets():
    """
    Không tự tạo Admin bằng publishable key.

    Hãy đăng ký tài khoản bình thường trước, sau đó
    cấp quyền admin bằng SQL Editor trong Supabase.
    """

    return True


# =====================================================
# 9. AUTHENTICATION PAGE
# =====================================================

def show_auth_page():

    st.title("FinSave - Tài khoản")

    login_tab, register_tab = st.tabs([
        "Đăng nhập",
        "Đăng ký"
    ])

    # -------------------------------------------------
    # LOGIN
    # -------------------------------------------------

    with login_tab:

        st.subheader("Đăng nhập FinSave")

        with st.form("login_form"):

            username = st.text_input(
                "Tên đăng nhập",
                placeholder="Nhập username"
            )

            password = st.text_input(
                "Mật khẩu",
                type="password"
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

    # -------------------------------------------------
    # REGISTER
    # -------------------------------------------------

    with register_tab:

        st.subheader("Tạo tài khoản mới")

        with st.form("register_form"):

            new_username = st.text_input(
                "Tên đăng nhập",
                placeholder="Ví dụ: finsave_user"
            )

            new_password = st.text_input(
                "Mật khẩu",
                type="password"
            )

            confirm_password = st.text_input(
                "Xác nhận mật khẩu",
                type="password"
            )

            submitted = st.form_submit_button(
                "Đăng ký",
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
