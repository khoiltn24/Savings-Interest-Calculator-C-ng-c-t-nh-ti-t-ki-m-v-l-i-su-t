
import streamlit as st
import pandas as pd
import plotly.express as px

from database import (
    get_all_users,
    get_calculations,
    get_savings_goals,
    get_interest_rates,
    update_user_role,
    add_interest_rate,
    delete_interest_rate,
    get_database_counts
)

from auth import (
    is_logged_in,
    get_current_user,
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

try:

    admin_initialized = create_admin_from_secrets()

except Exception as e:

    st.error(f"Không thể khởi tạo Admin: {e}")
    st.stop()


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
# 5. HELPER FUNCTIONS
# ==========================================

def to_dataframe(records):

    if records is None:
        return pd.DataFrame()

    if isinstance(records, pd.DataFrame):
        return records.copy()

    return pd.DataFrame(records)


def format_number(value):

    try:
        return f"{float(value or 0):,.0f}"
    except (TypeError, ValueError):
        return "0"


def get_user_calculation_counts(users_df, calculations_df):

    if users_df.empty:
        return pd.DataFrame(
            columns=["username", "total_calculations"]
        )

    if calculations_df.empty:

        result = users_df[["username"]].copy()

        result["total_calculations"] = 0

        return result.sort_values(
            "total_calculations",
            ascending=False
        )

    counts = (
        calculations_df.groupby("user_id")
        .size()
        .to_dict()
    )

    result = users_df[["id", "username"]].copy()

    result["total_calculations"] = result["id"].apply(
        lambda user_id: counts.get(str(user_id),
        counts.get(user_id, 0))
    )

    return (
        result[["username", "total_calculations"]]
        .sort_values(
            "total_calculations",
            ascending=False
        )
        .reset_index(drop=True)
    )


# ==========================================
# 6. LOAD DATA FROM JSON
# ==========================================

try:

    users_df = to_dataframe(
        get_all_users()
    )

    calculations_df = to_dataframe(
        get_calculations()
    )

    goals_df = to_dataframe(
        get_savings_goals()
    )

    rates_df = to_dataframe(
        get_interest_rates()
    )

    database_counts = get_database_counts()

except Exception as e:

    st.error(
        f"Không thể tải dữ liệu hệ thống: {e}"
    )

    st.stop()


# ==========================================
# 7. VALIDATE DATA
# ==========================================

if not users_df.empty:

    for column in ["id", "username", "role", "created_at"]:

        if column not in users_df.columns:
            users_df[column] = None


if not calculations_df.empty:

    for column in [
        "id",
        "user_id",
        "calculation_type",
        "principal",
        "interest_rate",
        "duration",
        "interest",
        "future_value",
        "created_at"
    ]:

        if column not in calculations_df.columns:
            calculations_df[column] = None


if not goals_df.empty:

    for column in [
        "id",
        "user_id",
        "goal_name",
        "target_amount",
        "current_amount",
        "deadline"
    ]:

        if column not in goals_df.columns:
            goals_df[column] = None


if not rates_df.empty:

    for column in [
        "id",
        "bank_name",
        "term_months",
        "interest_rate",
        "note",
        "updated_at"
    ]:

        if column not in rates_df.columns:
            rates_df[column] = None


# Chuyển đổi kiểu dữ liệu số

for column in [
    "principal",
    "interest_rate",
    "duration",
    "interest",
    "future_value"
]:

    if column in calculations_df.columns:

        calculations_df[column] = pd.to_numeric(
            calculations_df[column],
            errors="coerce"
        ).fillna(0)


if not calculations_df.empty:

    calculations_df["created_at"] = pd.to_datetime(
        calculations_df["created_at"],
        errors="coerce"
    )


# ==========================================
# 8. HEADER
# ==========================================

st.title("🛡️ FinSave Admin Dashboard")

st.markdown(
    f"""
    Welcome, **{admin['username']}**.

    Đây là khu vực quản trị hệ thống FinSave.
    """
)

st.caption(
    "Hệ thống hiện sử dụng JSON Local Storage."
)

st.divider()


# ==========================================
# 9. SYSTEM OVERVIEW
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
# 10. ADMIN TABS
# ==========================================

tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Analytics",
    "👥 Users",
    "🏦 Interest Rates",
    "🗄️ JSON Storage"
])


# ==========================================
# TAB 1: ANALYTICS
# ==========================================

with tab1:

    st.subheader("System Analytics")

    if not calculations_df.empty:

        chart_df = calculations_df.copy()

        chart_df = chart_df.dropna(
            subset=["created_at"]
        )

        if not chart_df.empty:

            # ------------------------------
            # CALCULATIONS BY TYPE
            # ------------------------------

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

            # ------------------------------
            # CALCULATIONS OVER TIME
            # ------------------------------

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

            # ------------------------------
            # INTEREST COMPARISON
            # ------------------------------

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

        st.info(
            "Chưa có dữ liệu tính toán để phân tích."
        )

    st.divider()

    # ------------------------------
    # USER ACTIVITY
    # ------------------------------

    st.subheader("User Activity")

    activity_df = get_user_calculation_counts(
        users_df,
        calculations_df
    )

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

        # ------------------------------
        # USER SEARCH
        # ------------------------------

        search_user = st.text_input(
            "Tìm kiếm người dùng",
            placeholder="Nhập username..."
        )

        display_users = users_df.copy()

        if search_user.strip():

            display_users = display_users[
                display_users["username"]
                .astype(str)
                .str.contains(
                    search_user.strip(),
                    case=False,
                    na=False
                )
            ]

        st.dataframe(
            display_users,
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            f"Tổng số tài khoản: {len(users_df)}"
        )

        st.divider()

        # ------------------------------
        # CHANGE USER ROLE
        # ------------------------------

        st.markdown("### Change User Role")

        editable_users = users_df[
            users_df["id"].astype(str)
            != str(admin["id"])
        ].copy()

        if not editable_users.empty:

            user_options = {
                f"{row['username']} (ID: {row['id']})":
                row["id"]
                for _, row in editable_users.iterrows()
            }

            selected_user_label = st.selectbox(
                "Chọn tài khoản",
                options=list(user_options.keys())
            )

            selected_user_id = user_options[
                selected_user_label
            ]

            selected_user = editable_users[
                editable_users["id"].astype(str)
                == str(selected_user_id)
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

                    result = update_user_role(
                        selected_user_id,
                        new_role
                    )

                    if result is None:

                        st.error(
                            "Không tìm thấy tài khoản."
                        )

                    else:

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

        st.info(
            "Chưa có tài khoản người dùng."
        )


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

    # ------------------------------
    # ADD / UPDATE INTEREST RATE
    # ------------------------------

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

                st.error(
                    "Vui lòng nhập tên ngân hàng."
                )

            else:

                try:

                    add_interest_rate(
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

    # ------------------------------
    # DISPLAY INTEREST RATES
    # ------------------------------

    st.markdown("### Current Interest Rates")

    if not rates_df.empty:

        display_rates = rates_df.copy()

        display_rates["interest_rate"] = (
            pd.to_numeric(
                display_rates["interest_rate"],
                errors="coerce"
            ).fillna(0) * 100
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

        # ------------------------------
        # DELETE INTEREST RATE
        # ------------------------------

        st.markdown("### Delete Interest Rate")

        rate_options = {
            (
                f"{row['bank_name']} - "
                f"{row['term_months']} tháng "
                f"(ID: {row['id']})"
            ): row["id"]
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

                deleted = delete_interest_rate(
                    selected_rate_id
                )

                if deleted:

                    st.success(
                        "Đã xóa lãi suất thành công."
                    )

                    st.rerun()

                else:

                    st.warning(
                        "Không tìm thấy lãi suất cần xóa."
                    )

            except Exception as e:

                st.error(
                    f"Không thể xóa lãi suất: {e}"
                )

    else:

        st.info(
            "Chưa có lãi suất nào được lưu trong hệ thống."
        )


# ==========================================
# TAB 4: JSON STORAGE OVERVIEW
# ==========================================

with tab4:

    st.subheader("JSON Storage Overview")

    st.caption(
        "Thống kê số lượng bản ghi trong kho dữ liệu JSON."
    )

    database_df = pd.DataFrame(
        [
            {
                "Data Collection": table,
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

    # ------------------------------
    # JSON RECORD CHART
    # ------------------------------

    fig = px.bar(
        database_df,
        x="Data Collection",
        y="Number of Records",
        text="Number of Records",
        title="JSON Storage Records"
    )

    fig.update_layout(
        template="plotly_dark"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.divider()

    st.markdown("### Storage Information")

    st.write(
        "**Storage type:** Local JSON"
    )

    st.write(
        "**Data file:** `.finsave_data.json`"
    )

    st.write(
        "**Collections:** users, calculations, "
        "savings_goals, interest_rates, settings"
    )

    st.warning(
        "Hãy sao lưu dữ liệu JSON thường xuyên. "
        "Không xóa hoặc chỉnh sửa trực tiếp file dữ liệu "
        "khi ứng dụng đang hoạt động."
    )


# ==========================================
# 11. FOOTER
# ==========================================

st.divider()

st.caption(
    "FinSave Admin Dashboard | "
    "JSON Storage | "
    "Authorized administrator access only."
)
