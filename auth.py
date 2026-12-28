
def create_admin_from_secrets():
    """
    Tạo hoặc cập nhật tài khoản Admin từ Streamlit Secrets.

    Nếu username đã tồn tại:
    - Nâng quyền thành admin.
    - Cập nhật mật khẩu theo Secrets.

    Nếu username chưa tồn tại:
    - Tạo tài khoản Admin mới.
    """

    try:
        admin_username = st.secrets["admin"]["username"]
        admin_password = st.secrets["admin"]["password"]

    except (KeyError, FileNotFoundError):
        return False

    if not admin_username or not admin_password:
        return False

    admin_username = validate_username(admin_username)
    validate_password(admin_password)

    # Mã hóa mật khẩu từ Secrets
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

            # Nâng cấp tài khoản đã tồn tại thành Admin
            cursor.execute(
                """
                UPDATE users
                SET role = 'admin',
                    password_hash = ?
                WHERE username = ?
                """,
                (password_hash, admin_username)
            )

            conn.commit()

            return True

        else:

            # Tạo tài khoản Admin mới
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

            return True

    finally:
        conn.close()
