

import streamlit as st
import pandas as pd
import plotly.express as px

from datetime import datetime
from database import get_connection

from auth import (
    is_logged_in,
    get_current_user,
    is_admin,
    create_admin_from_secrets
)


# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Admin Dashboard | FinSave",
    page_icon="🛡️",
    layout="wide"
)


# ==========================================
# 2. INITIALIZE ADMIN ACCOUNT
# ==========================================

# Phải chạy trước khi kiểm tra quyền Admin
admin_initialized = create_admin_from_secrets()

if not admin_initialized:
    st.error(
        "Không thể khởi tạo Admin. "
        "Hãy kiểm tra cấu hình Secrets trên Streamlit Cloud."
    )
    st.stop()


# ==========================================
# 3. CHECK LOGIN
# ==========================================

if not is_logged_in():

    st.warning("Vui lòng đăng nhập để tiếp tục.")

    st.stop()


# ==========================================
# 4. CHECK ADMIN PERMISSION
# ==========================================

admin = get_current_user()

if not admin or admin.get("role") != "admin":

    st.error(
        "Bạn không có quyền truy cập trang quản trị."
    )

    st.info(
        "Hãy đăng xuất và đăng nhập bằng tài khoản Admin."
    )

    st.stop()


st.success(
    f"Đăng nhập Admin thành công: {admin['username']}"
)


# ==========================================
# 5. DATABASE FUNCTIONS
# ==========================================

# Giữ nguyên toàn bộ code từ mục
# DATABASE FUNCTIONS trở xuống của file cũ.



# ==========================================
# 3. DATABASE FUNCTIONS
# ==========================================

def get_admin_statistics():

    conn = get_connection()

    users = pd.read_sql_query(
        "SELECT id, username, role, created_at FROM users",
        conn
    )

    calculations = pd.read_sql_query(
        """
        SELECT
            id,
            user_id,
            calculation_type,
            principal,
            interest_rate,
            duration,
            interest,
            future_value,
            created_at
        FROM calculations
        """,
        conn
    )

    goals = pd.read_sql_query(
        """
        SELECT
            id,
            user_id,
            goal_name,
            target_amount,
            current_amount,
            deadline
        FROM savings_goals
        """,
        conn
    )

    rates = pd.read_sql_query(
        """
        SELECT
            id,
            bank_name,
            term_months,
            interest_rate,
            note,
            updated_at
        FROM interest_rates
        ORDER BY bank_name, term_months
        """,
        conn
    )

    conn.close()

    return users, calculations, goals, rates


def get_user_calculation_counts():

    conn = get_connection()

    df = pd.read_sql_query(
        """
        SELECT
            users.username,
            COUNT(calculations.id) AS total_calculations
        FROM users
        LEFT JOIN calculations
            ON users.id = calculations.user_id
        GROUP BY users.id, users.username
        ORDER BY total_calculations DESC
        """,
        conn
    )

    conn.close()

    return df


def update_user_role(user_id, new_role):

    if new_role not in ["user", "admin"]:
        raise ValueError("Vai trò không hợp lệ.")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        UPDATE users
        SET role = ?
        WHERE id = ?
        """,
        (new_role, user_id)
    )

    conn.commit()
    conn.close()


def save_interest_rate(
    bank_name,
    term_months,
    interest_rate,
    note
):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO interest_rates (
            bank_name,
            term_months,
            interest_rate,
            note,
            updated_at
        )
        VALUES (?, ?, ?, ?, ?)

        ON CONFLICT(bank_name, term_months)
        DO UPDATE SET
            interest_rate = excluded.interest_rate,
            note = excluded.note,
            updated_at = excluded.updated_at
        """,
        (
            bank_name,
            term_months,
            interest_rate,
            note,
            datetime.now().isoformat(timespec="seconds")
        )
    )

    conn.commit()
    conn.close()


def remove_interest_rate(rate_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM interest_rates WHERE id = ?",
        (rate_id,)
    )

    conn.commit()
    conn.close()


def get_database_counts():

    conn = get_connection()
    cursor = conn.cursor()

    tables = [
        "users",
        "calculations",
        "savings_goals",
        "interest_rates",
        "settings"
    ]

    counts = {}

    for table in tables:

        cursor.execute(
            f"SELECT COUNT(*) FROM {table}"
        )

        counts[table] = cursor.fetchone()[0]

    conn.close()

    return counts


# ==========================================
# 4. HEADER
# ==========================================

st.title("🛡️ FinSave Admin Dashboard")

st.markdown(
    f"""
    Welcome, **{admin['username']}**.

    Đây là khu vực quản trị hệ thống FinSave.
    """
)

st.divider()


# ==========================================
# 5. LOAD DATA
# ==========================================

try:

    users_df, calculations_df, goals_df, rates_df = (
        get_admin_statistics()
    )

    database_counts = get_database_counts()

except Exception as e:

    st.error(f"Không thể tải dữ liệu hệ thống: {e}")
    st.stop()


# ==========================================
# 6. SYSTEM OVERVIEW
# ==========================================

st.subheader("1. Tổng quan hệ thống")

total_users = len(users_df)

total_admins = (
    len(users_df[users_df["role"] == "admin"])
    if not users_df.empty else 0
)

total_calculations = len(calculations_df)

total_goals = len(goals_df)

total_interest = (
    calculations_df["interest"].sum()
    if not calculations_df.empty else 0
)

col1, col2, col3, col4, col5 = st.columns(5)

col1.metric(
    "Tổng người dùng",
    f"{total_users:,}"
)

col2.metric(
    "Tài khoản Admin",
    f"{total_admins:,}"
)

col3.metric(
    "Phép tính",
    f"{total_calculations:,}"
)

col4.metric(
    "Mục tiêu tiết kiệm",
    f"{total_goals:,}"
)

col5.metric(
    "Tổng tiền lãi ghi nhận",
    f"{total_interest:,.0f} VNĐ"
)

st.divider()


# ==========================================
# 7. ADMIN TABS
# ==========================================

tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Analytics",
    "👥 Users",
    "🏦 Interest Rates",
    "🗄️ Database"
])


# ==========================================
# TAB 1: ANALYTICS
# ==========================================

with tab1:

    st.subheader("System Analytics")

    if not calculations_df.empty:

        chart_df = calculations_df.copy()

        chart_df["created_at"] = pd.to_datetime(
            chart_df["created_at"],
            errors="coerce"
        )

        chart_df = chart_df.dropna(
            subset=["created_at"]
        )

        if not chart_df.empty:

            # Calculations by type

            type_df = (
                chart_df.groupby("calculation_type")
                .size()
                .reset_index(name="total")
            )

            fig1 = px.pie(
                type_df,
                names="calculation_type",
                values="total",
                title="Calculations by Type",
                hole=0.45
            )

            fig1.update_layout(
                template="plotly_dark"
            )

            st.plotly_chart(
                fig1,
                use_container_width=True
            )

            # Calculations over time

            daily_df = (
                chart_df.assign(
                    date=chart_df["created_at"].dt.date
                )
                .groupby("date")
                .size()
                .reset_index(name="total")
            )

            fig2 = px.line(
                daily_df,
                x="date",
                y="total",
                markers=True,
                title="Calculation Activity Over Time",
                labels={
                    "date": "Date",
                    "total": "Number of Calculations"
                }
            )

            fig2.update_layout(
                template="plotly_dark"
            )

            st.plotly_chart(
                fig2,
                use_container_width=True
            )

            # Interest comparison

            interest_df = (
                chart_df.groupby("calculation_type")["interest"]
                .sum()
                .reset_index()
            )

            fig3 = px.bar(
                interest_df,
                x="calculation_type",
                y="interest",
                title="Total Recorded Interest by Type",
                labels={
                    "calculation_type": "Calculation Type",
                    "interest": "Interest (VND)"
                }
            )

            fig3.update_layout(
                template="plotly_dark"
            )

            st.plotly_chart(
                fig3,
                use_container_width=True
            )

    else:

        st.info("Chưa có dữ liệu tính toán để phân tích.")

    st.divider()

    st.subheader("User Activity")

    activity_df = get_user_calculation_counts()

    st.dataframe(
        activity_df,
        use_container_width=True,
        hide_index=True
    )


# ==========================================
# TAB 2: USER MANAGEMENT
# ==========================================

with tab2:

    st.subheader("User Management")

    st.caption(
        "Admin có thể xem danh sách tài khoản "
        "và thay đổi quyền truy cập."
    )

    if not users_df.empty:

        display_users = users_df.copy()

        st.dataframe(
            display_users,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        st.markdown("### Change User Role")

        editable_users = users_df[
            users_df["id"] != admin["id"]
        ].copy()

        if not editable_users.empty:

            user_options = {
                f"{row['username']} (ID: {row['id']})": int(row["id"])
                for _, row in editable_users.iterrows()
            }

            selected_user_label = st.selectbox(
                "Chọn tài khoản",
                options=list(user_options.keys())
            )

            selected_user_id = user_options[
                selected_user_label
            ]

            selected_user = users_df[
                users_df["id"] == selected_user_id
            ].iloc[0]

            current_role = selected_user["role"]

            new_role = st.selectbox(
                "Vai trò mới",
                options=["user", "admin"],
                index=(
                    0 if current_role == "user" else 1
                )
            )

            if st.button(
                "Cập nhật quyền người dùng",
                type="primary"
            ):

                try:

                    update_user_role(
                        selected_user_id,
                        new_role
                    )

                    st.success(
                        "Đã cập nhật quyền thành công."
                    )

                    st.rerun()

                except Exception as e:

                    st.error(
                        f"Không thể cập nhật quyền: {e}"
                    )

        else:

            st.info(
                "Không có tài khoản khác để thay đổi quyền."
            )

    else:

        st.info("Chưa có tài khoản người dùng.")


# ==========================================
# TAB 3: INTEREST RATE MANAGEMENT
# ==========================================

with tab3:

    st.subheader("Interest Rate Management")

    st.markdown(
        "Admin có thể thêm hoặc cập nhật lãi suất "
        "để lưu trữ trong hệ thống."
    )

    st.info(
        "Nhập lãi suất theo đơn vị %/năm. "
        "Ví dụ: 5.5 nghĩa là 5.5%/năm."
    )

    with st.form("add_interest_rate_form"):

        bank_name = st.text_input(
            "Tên ngân hàng",
            placeholder="Ví dụ: Vietcombank"
        )

        col1, col2 = st.columns(2)

        with col1:

            term_months = st.selectbox(
                "Kỳ hạn (tháng)",
                options=[1, 2, 3, 6, 9, 12, 18, 24, 36]
            )

        with col2:

            annual_rate_percent = st.number_input(
                "Lãi suất (%/năm)",
                min_value=0.0,
                max_value=100.0,
                value=5.0,
                step=0.1
            )

        note = st.text_input(
            "Ghi chú",
            placeholder="Nguồn thông tin hoặc điều kiện áp dụng"
        )

        submit_rate = st.form_submit_button(
            "💾 Lưu lãi suất",
            use_container_width=True
        )

        if submit_rate:

            if not bank_name.strip():

                st.error("Vui lòng nhập tên ngân hàng.")

            else:

                try:

                    save_interest_rate(
                        bank_name=bank_name.strip(),
                        term_months=term_months,
                        interest_rate=annual_rate_percent / 100,
                        note=note.strip()
                    )

                    st.success(
                        "Đã lưu lãi suất thành công."
                    )

                    st.rerun()

                except Exception as e:

                    st.error(
                        f"Không thể lưu lãi suất: {e}"
                    )

    st.divider()

    st.markdown("### Current Interest Rates")

    if not rates_df.empty:

        display_rates = rates_df.copy()

        display_rates["interest_rate"] = (
            display_rates["interest_rate"] * 100
        ).map(lambda x: f"{x:.2f}%")

        display_rates = display_rates.rename(
            columns={
                "id": "ID",
                "bank_name": "Ngân hàng",
                "term_months": "Kỳ hạn (tháng)",
                "interest_rate": "Lãi suất",
                "note": "Ghi chú",
                "updated_at": "Cập nhật lần cuối"
            }
        )

        st.dataframe(
            display_rates,
            use_container_width=True,
            hide_index=True
        )

        st.markdown("### Delete Interest Rate")

        rate_options = {
            (
                f"{row['bank_name']} - "
                f"{row['term_months']} tháng "
                f"(ID: {row['id']})"
            ): int(row["id"])
            for _, row in rates_df.iterrows()
        }

        selected_rate_label = st.selectbox(
            "Chọn lãi suất cần xóa",
            options=list(rate_options.keys())
        )

        selected_rate_id = rate_options[
            selected_rate_label
        ]

        confirm_rate_delete = st.checkbox(
            "Tôi xác nhận muốn xóa lãi suất này.",
            key="confirm_rate_delete"
        )

        if st.button(
            "🗑️ Xóa lãi suất",
            disabled=not confirm_rate_delete
        ):

            try:

                remove_interest_rate(
                    selected_rate_id
                )

                st.success("Đã xóa lãi suất.")

                st.rerun()

            except Exception as e:

                st.error(
                    f"Không thể xóa lãi suất: {e}"
                )

    else:

        st.info(
            "Chưa có lãi suất nào được lưu trong hệ thống."
        )


# ==========================================
# TAB 4: DATABASE OVERVIEW
# ==========================================

with tab4:

    st.subheader("Database Overview")

    st.caption(
        "Thống kê số lượng bản ghi trong từng bảng dữ liệu."
    )

    database_df = pd.DataFrame(
        [
            {
                "Table": table,
                "Number of Records": count
            }
            for table, count in database_counts.items()
        ]
    )

    st.dataframe(
        database_df,
        use_container_width=True,
        hide_index=True
    )

    fig = px.bar(
        database_df,
        x="Table",
        y="Number of Records",
        text="Number of Records",
        title="Database Records"
    )

    fig.update_layout(
        template="plotly_dark"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.warning(
        "Không chỉnh sửa trực tiếp hoặc xóa dữ liệu cơ sở dữ liệu "
        "nếu chưa có bản sao lưu."
    )


# ==========================================
# 8. FOOTER
# ==========================================

st.divider()

st.caption(
    "FinSave Admin Dashboard | "
    "Authorized administrator access only."
)
