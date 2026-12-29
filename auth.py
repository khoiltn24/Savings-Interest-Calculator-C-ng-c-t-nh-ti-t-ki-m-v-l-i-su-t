
import streamlit as st
import hashlib
import secrets
import re
from datetime import datetime, timezone

from database import get_supabase


# =====================================================
# 1. PASSWORD SECURITY
# =====================================================

def hash_password(password):
    """Hash password using PBKDF2."""

    salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        310000
    ).hex()

    return f"{salt}${password_hash}"


def verify_password(password, stored_hash):
    """Verify password against stored hash."""

    try:
        salt, password_hash = stored_hash.split("$")

        check_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            310000
        ).hex()

        return secrets.compare_digest(
            check_hash,
            password_hash
        )

    except Exception:
        return False


# =====================================================
# 2. USER VALIDATION
# =====================================================

def validate_username(username):

    if not username:
        return False, "Vui lòng nhập tên đăng nhập."

    if len(username) < 4 or len(username) > 30:
        return False, "Tên đăng nhập phải từ 4 đến 30 ký tự."

    if not re.match(r"^[a-zA-Z0-9_]+$", username):
        return False, "Chỉ sử dụng chữ cái, số và dấu gạch dưới."

    return True, ""


def validate_password(password):

    if len(password) < 8:
        return False, "Mật khẩu phải có ít nhất 8 ký tự."

    if not re.search(r"[A-Za-z]", password):
        return False, "Mật khẩu phải có ít nhất một chữ cái."

    if not re.search(r"\d", password):
        return False, "Mật khẩu phải có ít nhất một chữ số."

    return True, ""


# =====================================================
# 3. CREATE USER
# =====================================================

def create_user(username, password, role="user"):

    valid, message = validate_username(username)

    if not valid:
        return False, message

    valid, message = validate_password(password)

    if not valid:
        return False, message

    username = username.strip().lower()

    # Không cho người dùng tự đăng ký tài khoản Admin
    if role != "user":
        return False, "Không được phép tự đăng ký quyền Admin."

    supabase = get_supabase()

    try:
        existing = (
            supabase.table("profiles")
            .select("id")
            .eq("username", username)
            .execute()
        )

        if existing.data:
            return False, "Tên đăng nhập đã tồn tại."

        # Supabase Auth sử dụng email để đăng nhập.
        # Tài khoản FinSave hiện dùng username nên tạo email nội bộ.
        email = f"{username}@finsave.local"

        result = supabase.auth.sign_up({
            "email": email,
            "password": password
        })

        if not result.user:
            return False, "Không thể tạo tài khoản."

        user_id = str(result.user.id)

        # Lưu thông tin hồ sơ
        supabase.table("profiles").insert({
            "id": user_id,
            "username": username,
            "role": "user"
        }).execute()

        return True, "Đăng ký tài khoản thành công!"

    except Exception as e:
        return False, f"Lỗi đăng ký: {str(e)}"


# =====================================================
# 4. AUTHENTICATE USER
# =====================================================

def authenticate_user(username, password):

    username = username.strip().lower()

    supabase = get_supabase()

    try:
        email = f"{username}@finsave.local"

        result = supabase.auth.sign_in_with_password({
            "email": email,
            "password": password
        })

        if not result.user:
            return None

        user_id = str(result.user.id)

        profile = (
            supabase.table("profiles")
            .select("*")
            .eq("id", user_id)
            .single()
            .execute()
        )

        if not profile.data:
            return None

        user = profile.data

        return {
            "id": user_id,
            "username": user["username"],
            "role": user.get("role", "user")
        }

    except Exception:
        return None


# =====================================================
# 5. SESSION MANAGEMENT
# =====================================================

def is_logged_in():

    return st.session_state.get("user") is not None


def get_current_user():

    return st.session_state.get("user")


def get_user_by_id(user_id):

    supabase = get_supabase()

    try:
        result = (
            supabase.table("profiles")
            .select("*")
            .eq("id", str(user_id))
            .single()
            .execute()
        )

        return result.data

    except Exception:
        return None


def is_admin():

    if not is_logged_in():
        return False

    user = get_current_user()

    # Đọc lại quyền từ Supabase để tránh dùng role cũ trong session
    profile = get_user_by_id(user["id"])

    if not profile:
        return False

    user["role"] = profile.get("role", "user")

    st.session_state["user"] = user

    return user["role"] == "admin"


# =====================================================
# 6. ACCESS CONTROL
# =====================================================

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
        supabase = get_supabase()
        supabase.auth.sign_out()
    except Exception:
        pass

    st.session_state.pop("user", None)

    st.rerun()


# =====================================================
# 8. INITIALIZE ADMIN
# =====================================================

def create_admin_from_secrets():

    """
    Tạo tài khoản Admin đầu tiên từ Streamlit Secrets.

    Secrets cần có:
    [admin]
    username = "admin"
    password = "YourStrongPassword123"
    """

    try:

        if "admin" not in st.secrets:
            return False

        admin_config = st.secrets["admin"]

        username = str(admin_config["username"]).strip().lower()
        password = str(admin_config["password"])

        valid, message = validate_username(username)

        if not valid:
            return False

        valid, message = validate_password(password)

        if not valid:
            return False

        supabase = get_supabase()

        email = f"{username}@finsave.local"

        # Kiểm tra tài khoản Admin đã tồn tại chưa
        existing = (
            supabase.table("profiles")
            .select("id, username, role")
            .eq("username", username)
            .execute()
        )

        if existing.data:

            admin_id = existing.data[0]["id"]

            # Chỉ nâng quyền tài khoản được khai báo trong Secrets
            supabase.table("profiles").update({
                "role": "admin"
            }).eq("id", admin_id).execute()

            return True

        # Tạo tài khoản Supabase Auth
        result = supabase.auth.sign_up({
            "email": email,
            "password": password
        })

        if not result.user:
            return False

        admin_id = str(result.user.id)

        # Ghi hồ sơ Admin vào bảng profiles
        supabase.table("profiles").insert({
            "id": admin_id,
            "username": username,
            "role": "admin"
        }).execute()

        return True

    except Exception as e:

        print("Admin initialization error:", str(e))

        return False


# =====================================================
# 9. LOGIN / REGISTER INTERFACE
# =====================================================

def show_auth_page():

    st.title("FinSave - Đăng nhập")

    tab_login, tab_register = st.tabs([
        "Đăng nhập",
        "Đăng ký"
    ])

    with tab_login:

        st.subheader("Đăng nhập tài khoản")

        username = st.text_input(
            "Tên đăng nhập",
            key="login_username"
        )

        password = st.text_input(
            "Mật khẩu",
            type="password",
            key="login_password"
        )

        if st.button(
            "Đăng nhập",
            use_container_width=True
        ):

            if not username or not password:

                st.error("Vui lòng nhập đầy đủ thông tin.")

            else:

                user = authenticate_user(
                    username,
                    password
                )

                if user:

                    st.session_state["user"] = user

                    st.success("Đăng nhập thành công!")

                    st.rerun()

                else:

                    st.error(
                        "Tên đăng nhập hoặc mật khẩu không chính xác."
                    )

    with tab_register:

        st.subheader("Tạo tài khoản mới")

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

        if st.button(
            "Đăng ký",
            use_container_width=True
        ):

            if new_password != confirm_password:

                st.error("Mật khẩu xác nhận không trùng khớp.")

            else:

                success, message = create_user(
                    new_username,
                    new_password
                )

                if success:

                    st.success(message)

                else:

                    st.error(message)
