
import streamlit as st
import sqlite3
import hashlib
import secrets
import hmac
import re

from database import get_connection


# =====================================================
# 1. CẤU HÌNH BẢO MẬT
# =====================================================

HASH_ITERATIONS = 310_000
SALT_SIZE = 16


# =====================================================
# 2. MÃ HÓA MẬT KHẨU
# =====================================================

def hash_password(password):
    """
    Mã hóa mật khẩu bằng PBKDF2-HMAC-SHA256.
    Mỗi mật khẩu có salt ngẫu nhiên riêng.
    """

    if not password:
        raise ValueError("Mật khẩu không được để trống.")

    salt = secrets.token_bytes(SALT_SIZE)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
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

        iterations = int(iterations)

        if not 100_000 <= iterations <= 2_000_000:
            return False

        salt = bytes.fromhex(salt_hex)
        expected_hash = bytes.fromhex(hash_hex)

        actual_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            iterations
        )

        return hmac.compare_digest(
            actual_hash,
            expected_hash
        )

    except (ValueError, TypeError, AttributeError):
        return False


# =====================================================
# 3. KIỂM TRA TÊN ĐĂNG NHẬP
# =====================================================

def validate_username(username):
    """
    Tên đăng nhập:
    - Từ 4 đến 30 ký tự.
    - Chỉ gồm chữ, số và dấu gạch dưới.
    """

    if not isinstance(username, str):
        raise ValueError("Tên đăng nhập không hợp lệ.")

    username = username.strip()

    if not re.fullmatch(r"[A-Za-z0-9_]{4,30}", username):
        raise ValueError(
            "Tên đăng nhập phải có 4-30 ký tự, "
            "chỉ gồm chữ, số hoặc dấu gạch dưới."
        )

    return username


# =====================================================
# 4. KIỂM TRA MẬT KHẨU
# =====================================================

def validate_password(password):
    """
    Yêu cầu mật khẩu:
    - Ít nhất 8 ký tự.
    - Có ít nhất một chữ cái.
    - Có ít nhất một chữ số.
    """

    if not isinstance(password, str):
        raise ValueError("Mật khẩu không hợp lệ.")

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
# 5. TẠO TÀI KHOẢN
# =====================================================

def create_user(username, password, role="user"):
    """
    Tạo tài khoản mới trong SQLite.
    Không lưu mật khẩu dạng văn bản.
    """

    username = validate_username(username)

    validate_password(password)

    if role not in ("user", "admin"):
        raise ValueError(
            "Vai trò tài khoản không hợp lệ."
        )

    password_hash = hash_password(password)

    conn = get_connection()

    try:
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

        return True

    except sqlite3.IntegrityError:
        raise ValueError(
            "Tên đăng nhập đã tồn tại."
        )

    finally:
        conn.close()


# =====================================================
# 6. XÁC THỰC ĐĂNG NHẬP
# =====================================================

def authenticate_user(username, password):
    """
    Kiểm tra thông tin đăng nhập.

    Trả về thông tin tài khoản nếu thành công.
    Trả về None nếu thất bại.
    """

    if not isinstance(username, str):
        return None

    if not isinstance(password, str):
        return None

    username = username.strip()

    if not username or not password:
        return None

    conn = get_connection()

    try:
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

        if not user:
            return None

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

    finally:
        conn.close()


# =====================================================
# 7. LẤY THÔNG TIN NGƯỜI DÙNG
# =====================================================

def get_user_by_id(user_id):
    """
    Lấy thông tin tài khoản theo ID.
    Không trả về mật khẩu.
    """

    conn = get_connection()

    try:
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

        if not user:
            return None

        return {
            "id": user["id"],
            "username": user["username"],
            "role": user["role"],
            "created_at": user["created_at"]
        }

    finally:
        conn.close()


# =====================================================
# 8. KIỂM TRA ĐĂNG NHẬP
# =====================================================

def is_logged_in():
    """
    Kiểm tra người dùng đã đăng nhập hay chưa.
    """

    return (
        "user" in st.session_state
        and st.session_state["user"] is not None
    )


def get_current_user():
    """
    Trả về thông tin người dùng hiện tại.
    """

    if not is_logged_in():
        return None

    return st.session_state["user"]


# =====================================================
# 9. KIỂM TRA QUYỀN ADMIN
# =====================================================

def is_admin():
    """
    Kiểm tra người dùng hiện tại có quyền Admin không.
    """

    user = get_current_user()

    if user is None:
        return False

    # Kiểm tra quyền mới nhất trong database.
    latest_user = get_user_by_id(user["id"])

    if latest_user is None:
        st.session_state.pop("user", None)
        return False

    # Cập nhật lại thông tin quyền trong session.
    st.session_state["user"] = latest_user

    return latest_user.get("role") == "admin"


def require_login():
    """
    Chặn người chưa đăng nhập truy cập trang yêu cầu tài khoản.
    """

    if not is_logged_in():
        st.warning(
            "Vui lòng đăng nhập để sử dụng chức năng này."
        )
        st.stop()


def require_admin():
    """
    Chỉ tài khoản Admin mới được truy cập.
    """

    require_login()

    if not is_admin():
        st.error(
            "Bạn không có quyền truy cập trang quản trị."
        )
        st.stop()


# =====================================================
# 10. ĐĂNG XUẤT
# =====================================================

def logout():
    """
    Xóa thông tin đăng nhập khỏi session.
    """

    st.session_state.pop("user", None)

    st.rerun()


# =====================================================
# 11. TẠO ADMIN TỪ STREAMLIT SECRETS
# =====================================================

def create_admin_from_secrets():
    """
    Khởi tạo Admin nếu tài khoản chưa tồn tại.

    Cấu hình trong Streamlit Secrets:

    [admin]
    username = "..."
    password = "..."
    """

    try:
        admin_username = st.secrets["admin"]["username"]
        admin_password = st.secrets["admin"]["password"]

    except Exception:
        # Chưa cấu hình Secrets thì không tạo Admin.
        return False

    if not admin_username or not admin_password:
        return False

    admin_username = validate_username(admin_username)

    validate_password(admin_password)

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT id, role
            FROM users
            WHERE username = ?
            """,
            (admin_username,)
        )

        existing_user = cursor.fetchone()

        if existing_user:
            # Không tự động nâng quyền tài khoản đã tồn tại.
            return existing_user["role"] == "admin"

    finally:
        conn.close()

    create_user(
        username=admin_username,
        password=admin_password,
        role="admin"
    )

    return True


# =====================================================
# 12. GIAO DIỆN ĐĂNG NHẬP VÀ ĐĂNG KÝ
# =====================================================

def show_auth_page():
    """
    Hiển thị giao diện đăng nhập và đăng ký.
    """

    st.title("FinSave")

    st.subheader(
        "Chào mừng bạn đến với FinSave"
    )

    st.write(
        "Công cụ tính toán và quản lý kế hoạch tiết kiệm."
    )

    login_tab, register_tab = st.tabs(
        ["Đăng nhập", "Đăng ký"]
    )

    # -------------------------------------------------
    # TAB 1: ĐĂNG NHẬP
    # -------------------------------------------------

    with login_tab:

        st.subheader("Đăng nhập tài khoản")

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

            submitted = st.form_submit_button(
                "Đăng nhập",
                use_container_width=True
            )

            if submitted:

                if not username or not password:

                    st.error(
                        "Vui lòng nhập đầy đủ thông tin."
                    )

                else:

                    user = authenticate_user(
                        username,
                        password
                    )

                    if user:

                        st.session_state["user"] = user

                        st.success(
                            "Đăng nhập thành công!"
                        )

                        st.rerun()

                    else:

                        st.error(
                            "Tên đăng nhập hoặc mật khẩu "
                            "không chính xác."
                        )

    # -------------------------------------------------
    # TAB 2: ĐĂNG KÝ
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

            register_submitted = st.form_submit_button(
                "Tạo tài khoản",
                use_container_width=True
            )

            if register_submitted:

                if not new_username or not new_password:

                    st.error(
                        "Vui lòng nhập đầy đủ thông tin."
                    )

                elif new_password != confirm_password:

                    st.error(
                        "Mật khẩu xác nhận không khớp."
                    )

                else:

                    try:

                        create_user(
                            username=new_username,
                            password=new_password,
                            role="user"
                        )

                        st.success(
                            "Đăng ký thành công! "
                            "Bạn có thể đăng nhập ngay."
                        )

                    except ValueError as error:

                        st.error(str(error))
