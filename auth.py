
import streamlit as st
import sqlite3
import hashlib
import secrets
import hmac
import re

from database import get_connection


# =====================================================
# 1. PASSWORD CONFIGURATION
# =====================================================

HASH_ALGORITHM = "sha256"
HASH_ITERATIONS = 310000
SALT_LENGTH = 16


# =====================================================
# 2. PASSWORD HASHING
# =====================================================

def hash_password(password):
    """
    Mã hóa mật khẩu bằng PBKDF2-HMAC-SHA256.
    Mỗi mật khẩu sử dụng một salt ngẫu nhiên.
    """

    if not isinstance(password, str) or not password:
        raise ValueError("Mật khẩu không hợp lệ.")

    salt = secrets.token_bytes(SALT_LENGTH)

    password_hash = hashlib.pbkdf2_hmac(
        HASH_ALGORITHM,
        password.encode("utf-8"),
        salt,
        HASH_ITERATIONS
    )

    return (
        f"pbkdf2_sha256${HASH_ITERATIONS}$"
        f"{salt.hex()}${password_hash.hex()}"
    )


def verify_password(password, stored_hash):
    """
    Kiểm tra mật khẩu nhập vào với mật khẩu đã mã hóa.
    """

    try:
        algorithm, iterations, salt_hex, hash_hex = (
            stored_hash.split("$")
        )

        if algorithm != "pbkdf2_sha256":
            return False

        salt = bytes.fromhex(salt_hex)
        expected_hash = bytes.fromhex(hash_hex)

        actual_hash = hashlib.pbkdf2_hmac(
            HASH_ALGORITHM,
            password.encode("utf-8"),
            salt,
            int(iterations)
        )

        return hmac.compare_digest(
            actual_hash,
            expected_hash
        )

    except (ValueError, TypeError, AttributeError):
        return False


# =====================================================
# 3. VALIDATE USERNAME
# =====================================================

def validate_username(username):
    """
    Username:
    - Từ 4 đến 30 ký tự.
    - Chỉ chứa chữ cái, số và dấu gạch dưới.
    """

    username = str(username).strip()

    if len(username) < 4 or len(username) > 30:
        raise ValueError(
            "Tên đăng nhập phải có từ 4 đến 30 ký tự."
        )

    if not re.fullmatch(r"[a-zA-Z0-9_]+", username):
        raise ValueError(
            "Tên đăng nhập chỉ được chứa chữ cái, số và dấu gạch dưới."
        )

    return username


# =====================================================
# 4. VALIDATE PASSWORD
# =====================================================

def validate_password(password):
    """
    Mật khẩu phải:
    - Có ít nhất 8 ký tự.
    - Có ít nhất một chữ cái.
    - Có ít nhất một chữ số.
    """

    if len(password) < 8:
        raise ValueError(
            "Mật khẩu phải có ít nhất 8 ký tự."
        )

    if not re.search(r"[A-Za-z]", password):
        raise ValueError(
            "Mật khẩu phải có ít nhất một chữ cái."
        )

    if not re.search(r"\d", password):
        raise ValueError(
            "Mật khẩu phải có ít nhất một chữ số."
        )

    return True


# =====================================================
# 5. CREATE USER
# =====================================================

def create_user(username, password, role="user"):
    """
    Tạo tài khoản mới.

    Người dùng thông thường không được tự đăng ký Admin.
    """

    try:
        username = validate_username(username)
        validate_password(password)

        # Không cho phép đăng ký quyền Admin từ giao diện
        role = "user"

        password_hash = hash_password(password)

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO users (
                username,
                password_hash,
                role
            )
            VALUES (?, ?, ?)
            """,
            (username, password_hash, role)
        )

        conn.commit()

        user_id = cursor.lastrowid

        conn.close()

        return {
            "success": True,
            "user_id": user_id,
            "message": "Đăng ký tài khoản thành công."
        }

    except sqlite3.IntegrityError:
        return {
            "success": False,
            "message": "Tên đăng nhập đã tồn tại."
        }

    except ValueError as e:
        return {
            "success": False,
            "message": str(e)
        }

    except Exception:
        return {
            "success": False,
            "message": "Không thể tạo tài khoản. Vui lòng thử lại."
        }


# =====================================================
# 6. GET USER BY ID
# =====================================================

def get_user_by_id(user_id):
    """
    Lấy thông tin người dùng từ SQLite.
    Không trả về password_hash.
    """

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id, username, role, created_at
        FROM users
        WHERE id = ?
        """,
        (user_id,)
    )

    user = cursor.fetchone()

    conn.close()

    if user is None:
        return None

    return dict(user)


# =====================================================
# 7. AUTHENTICATE USER
# =====================================================

def authenticate_user(username, password):
    """
    Xác thực tài khoản và mật khẩu.
    Trả về thông tin người dùng nếu thành công.
    """

    username = str(username).strip()

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id, username, password_hash, role
        FROM users
        WHERE username = ?
        """,
        (username,)
    )

    user = cursor.fetchone()

    conn.close()

    if user is None:
        return None

    user = dict(user)

    if not verify_password(
        password,
        user["password_hash"]
    ):
        return None

    return {
        "id": user["id"],
        "username": user["username"],
        "role": user["role"]
    }


# =====================================================
# 8. SESSION MANAGEMENT
# =====================================================

def set_login_session(user):
    """
    Lưu thông tin đăng nhập vào Streamlit Session State.
    """

    st.session_state["user_id"] = user["id"]
    st.session_state["username"] = user["username"]


def is_logged_in():
    """
    Kiểm tra tài khoản còn tồn tại trong database.
    """

    user_id = st.session_state.get("user_id")

    if user_id is None:
        return False

    user = get_user_by_id(user_id)

    if user is None:
        logout()
        return False

    return True


def get_current_user():
    """
    Lấy thông tin tài khoản hiện tại.
    Luôn đọc quyền mới nhất từ database.
    """

    user_id = st.session_state.get("user_id")

    if user_id is None:
        return None

    user = get_user_by_id(user_id)

    if user is None:
        logout()
        return None

    return user


def is_admin():
    """
    Kiểm tra quyền Admin trực tiếp từ database.
    """

    user = get_current_user()

    if not user:
        return False

    return user.get("role") == "admin"


# =====================================================
# 9. REQUIRE LOGIN
# =====================================================

def require_login():
    """
    Chặn người chưa đăng nhập.
    """

    if not is_logged_in():

        st.warning(
            "Vui lòng đăng nhập để sử dụng chức năng này."
        )

        st.stop()


# =====================================================
# 10. REQUIRE ADMIN
# =====================================================

def require_admin():
    """
    Chỉ cho phép Admin truy cập.
    """

    if not is_logged_in():

        st.error(
            "Bạn cần đăng nhập để truy cập trang này."
        )

        st.stop()

    if not is_admin():

        st.error(
            "Bạn không có quyền truy cập trang quản trị."
        )

        st.stop()


# =====================================================
# 11. LOGOUT
# =====================================================

def logout():
    """
    Xóa thông tin đăng nhập khỏi Session State.
    """

    st.session_state.pop("user_id", None)
    st.session_state.pop("username", None)

    st.rerun()


# =====================================================
# 12. CREATE ADMIN FROM STREAMLIT SECRETS
# =====================================================

def create_admin_from_secrets():
    """
    Tạo hoặc đồng bộ tài khoản Admin từ Streamlit Secrets.

    Cấu hình:

    [admin]
    username = "admin"
    password = "YourStrongPassword123"

    Nếu tài khoản đã tồn tại:
    - Cập nhật quyền thành admin.
    - Đồng bộ mật khẩu theo Secrets.

    Nếu chưa tồn tại:
    - Tạo tài khoản Admin mới.
    """

    # Chỉ thực hiện một lần trong mỗi Streamlit session
    if st.session_state.get("_admin_initialized", False):
        return True

    try:
        admin_username = st.secrets["admin"]["username"]
        admin_password = st.secrets["admin"]["password"]

        admin_username = validate_username(admin_username)
        validate_password(admin_password)

    except (KeyError, FileNotFoundError):
        return False

    except ValueError as e:
        st.error(f"Cấu hình Admin không hợp lệ: {e}")
        return False

    password_hash = hash_password(admin_password)

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT id
            FROM users
            WHERE username = ?
            """,
            (admin_username,)
        )

        existing_user = cursor.fetchone()

        if existing_user:

            cursor.execute(
                """
                UPDATE users
                SET role = 'admin',
                    password_hash = ?
                WHERE username = ?
                """,
                (password_hash, admin_username)
            )

        else:

            cursor.execute(
                """
                INSERT INTO users (
                    username,
                    password_hash,
                    role
                )
                VALUES (?, ?, 'admin')
                """,
                (admin_username, password_hash)
            )

        conn.commit()

        st.session_state["_admin_initialized"] = True

        return True

    except Exception as e:

        st.error(
            f"Không thể khởi tạo tài khoản Admin: {e}"
        )

        return False

    finally:
        conn.close()


# =====================================================
# 13. LOGIN AND REGISTER INTERFACE
# =====================================================

def show_auth_page():
    """
    Hiển thị giao diện đăng nhập và đăng ký.
    """

    login_tab, register_tab = st.tabs(
        ["🔐 Đăng nhập", "📝 Đăng ký"]
    )

    # -------------------------------------------------
    # LOGIN
    # -------------------------------------------------

    with login_tab:

        st.subheader("Đăng nhập FinSave")

        with st.form("login_form"):

            username = st.text_input(
                "Tên đăng nhập",
                key="login_username"
            )

            password = st.text_input(
                "Mật khẩu",
                type="password",
                key="login_password"
            )

            submit_login = st.form_submit_button(
                "Đăng nhập",
                use_container_width=True
            )

        if submit_login:

            if not username or not password:

                st.error(
                    "Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu."
                )

            else:

                user = authenticate_user(
                    username,
                    password
                )

                if user:

                    set_login_session(user)

                    st.success(
                        f"Xin chào {user['username']}!"
                    )

                    st.rerun()

                else:

                    st.error(
                        "Tên đăng nhập hoặc mật khẩu không chính xác."
                    )

    # -------------------------------------------------
    # REGISTER
    # -------------------------------------------------

    with register_tab:

        st.subheader("Tạo tài khoản mới")

        with st.form("register_form"):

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
                key="register_confirm_password"
            )

            submit_register = st.form_submit_button(
                "Đăng ký tài khoản",
                use_container_width=True
            )

        if submit_register:

            if not new_username or not new_password or not confirm_password:

                st.error(
                    "Vui lòng nhập đầy đủ thông tin."
                )

            elif new_password != confirm_password:

                st.error(
                    "Mật khẩu xác nhận không khớp."
                )

            else:

                result = create_user(
                    new_username,
                    new_password,
                    role="user"
                )

                if result["success"]:

                    st.success(result["message"])

                    st.info(
                        "Bạn có thể chuyển sang tab Đăng nhập."
                    )

                else:

                    st.error(result["message"])


# =====================================================
# 14. AUTHENTICATION STATUS
# =====================================================

def show_user_info():
    """
    Hiển thị thông tin người dùng trong giao diện.
    """

    if not is_logged_in():

        st.info("Bạn chưa đăng nhập.")

        return

    user = get_current_user()

    if user:

        st.write(
            f"**Tài khoản:** {user['username']}"
        )

        if user["role"] == "admin":

            st.success("Quyền: Admin")

        else:

            st.info("Quyền: User")
