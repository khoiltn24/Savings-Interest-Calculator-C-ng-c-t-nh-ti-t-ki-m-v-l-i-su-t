
import streamlit as st
import pandas as pd
import plotly.express as px

from database import get_calculations, delete_calculation
from auth import is_logged_in, get_current_user, require_login


# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Lịch Sử Tính Toán | FinSave",
    page_icon="📜",
    layout="wide"
)


# ==========================================
# 2. AUTHENTICATION
# ==========================================

if not is_logged_in():
    st.warning("Vui lòng đăng nhập để xem lịch sử tính toán.")
    require_login()
    st.stop()

user = get_current_user()

if not user or not user.get("id"):
    st.error("Không thể xác định tài khoản hiện tại.")
    st.stop()

user_id = user["id"]


# ==========================================
# 3. PAGE HEADER
# ==========================================

st.title("📜 Lịch Sử Tính Toán")

st.markdown(
    "Theo dõi, tìm kiếm và quản lý các phép tính "
    "tài chính đã được lưu trong FinSave."
)

st.divider()


# ==========================================
# 4. LOAD CALCULATION HISTORY FROM JSON
# ==========================================

@st.cache_data(ttl=2)
def load_history():

    records = get_calculations()

    if records is None:
        return pd.DataFrame()

    if isinstance(records, pd.DataFrame):
        df = records.copy()
    else:
        df = pd.DataFrame(records)

    return df


def refresh_history():
    load_history.clear()


try:

    history_df = load_history()

except Exception as e:

    st.error(f"Không thể tải lịch sử tính toán: {e}")
    st.stop()


# ==========================================
# 5. VALIDATE DATA
# ==========================================

required_columns = [
    "id",
    "user_id",
    "calculation_type",
    "principal",
    "interest_rate",
    "duration",
    "interest",
    "future_value",
    "created_at"
]

if history_df.empty:

    st.info(
        "Bạn chưa có lịch sử tính toán. "
        "Hãy thực hiện một phép tính và lưu kết quả "
        "để xem tại đây."
    )

    st.stop()


missing_columns = [
    column for column in required_columns
    if column not in history_df.columns
]

if missing_columns:

    st.error(
        "Dữ liệu JSON thiếu các trường: "
        + ", ".join(missing_columns)
    )

    st.stop()


# Chỉ hiển thị dữ liệu của tài khoản hiện tại

history_df = history_df[
    history_df["user_id"].astype(str) == str(user_id)
].copy()


if history_df.empty:

    st.info(
        "Bạn chưa có lịch sử tính toán. "
        "Hãy thực hiện một phép tính và lưu kết quả "
        "để xem tại đây."
    )

    st.stop()


# Chuyển các trường số về kiểu dữ liệu phù hợp

numeric_columns = [
    "principal",
    "interest_rate",
    "duration",
    "interest",
    "future_value"
]

for column in numeric_columns:

    history_df[column] = pd.to_numeric(
        history_df[column],
        errors="coerce"
    ).fillna(0)


history_df["created_at"] = pd.to_datetime(
    history_df["created_at"],
    errors="coerce"
)

history_df["calculation_type"] = (
    history_df["calculation_type"]
    .fillna("Không xác định")
    .astype(str)
)


# ==========================================
# 6. SUMMARY DASHBOARD
# ==========================================

st.subheader("1. Tổng quan lịch sử")

total_calculations = len(history_df)

total_principal = history_df["principal"].sum()

total_interest = history_df["interest"].sum()

total_future_value = history_df["future_value"].sum()

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Tổng số phép tính",
    f"{total_calculations:,}"
)

col2.metric(
    "Tổng vốn được ghi nhận",
    f"{total_principal:,.0f} VNĐ"
)

col3.metric(
    "Tổng tiền lãi được ghi nhận",
    f"{total_interest:,.0f} VNĐ"
)

col4.metric(
    "Tổng giá trị tương lai",
    f"{total_future_value:,.0f} VNĐ"
)

st.caption(
    "Các tổng số trên cộng tất cả bản ghi đã lưu, "
    "không đại diện cho số dư tài khoản hoặc tài sản thực tế."
)

st.divider()


# ==========================================
# 7. FILTER AND SEARCH
# ==========================================

st.subheader("2. Tìm kiếm và lọc dữ liệu")

col1, col2 = st.columns(2)

calculation_types = sorted(
    history_df["calculation_type"].unique().tolist()
)

with col1:

    selected_types = st.multiselect(
        "Loại tính toán",
        options=calculation_types,
        default=calculation_types
    )

with col2:

    search_text = st.text_input(
        "Tìm kiếm",
        placeholder="Nhập loại tính toán hoặc số tiền..."
    )


filtered_df = history_df.copy()

if selected_types:

    filtered_df = filtered_df[
        filtered_df["calculation_type"].isin(selected_types)
    ]

else:

    filtered_df = filtered_df.iloc[0:0]


if search_text.strip():

    search = search_text.strip().lower()

    text_mask = (
        filtered_df["calculation_type"]
        .str.lower()
        .str.contains(search, na=False)
    )

    numeric_mask = pd.Series(
        False,
        index=filtered_df.index
    )

    for column in numeric_columns:

        numeric_mask |= (
            filtered_df[column]
            .astype(str)
            .str.contains(search, na=False)
        )

    filtered_df = filtered_df[
        text_mask | numeric_mask
    ]


# ==========================================
# 8. DATE FILTER
# ==========================================

st.subheader("3. Lọc theo thời gian")

valid_dates = filtered_df["created_at"].dropna()

if not valid_dates.empty:

    min_date = valid_dates.min().date()
    max_date = valid_dates.max().date()

    col1, col2 = st.columns(2)

    with col1:

        start_date = st.date_input(
            "Từ ngày",
            value=min_date,
            min_value=min_date,
            max_value=max_date
        )

    with col2:

        end_date = st.date_input(
            "Đến ngày",
            value=max_date,
            min_value=min_date,
            max_value=max_date
        )

    if start_date > end_date:

        st.error(
            "Ngày bắt đầu không được sau ngày kết thúc."
        )

        filtered_df = filtered_df.iloc[0:0]

    else:

        date_mask = (
            filtered_df["created_at"].dt.date >= start_date
        ) & (
            filtered_df["created_at"].dt.date <= end_date
        )

        filtered_df = filtered_df[date_mask]

else:

    st.info("Không có dữ liệu ngày hợp lệ để lọc.")


# ==========================================
# 9. DISPLAY HISTORY TABLE
# ==========================================

st.divider()

st.subheader("4. Danh sách lịch sử")

st.write(
    f"Tìm thấy **{len(filtered_df)}** bản ghi."
)

if not filtered_df.empty:

    display_df = filtered_df.copy()

    display_df = display_df.rename(
        columns={
            "id": "ID",
            "calculation_type": "Loại tính toán",
            "principal": "Vốn ban đầu (VNĐ)",
            "interest_rate": "Lãi suất",
            "duration": "Thời gian (năm)",
            "interest": "Tiền lãi (VNĐ)",
            "future_value": "Giá trị tương lai (VNĐ)",
            "created_at": "Ngày thực hiện"
        }
    )

    display_df["Lãi suất"] = (
        display_df["Lãi suất"] * 100
    ).map(lambda x: f"{x:.2f}%")

    for column in [
        "Vốn ban đầu (VNĐ)",
        "Tiền lãi (VNĐ)",
        "Giá trị tương lai (VNĐ)"
    ]:

        display_df[column] = display_df[column].map(
            lambda x: f"{x:,.0f}"
        )

    display_df["Ngày thực hiện"] = (
        display_df["Ngày thực hiện"]
        .dt.strftime("%d/%m/%Y %H:%M")
    )

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True
    )

else:

    st.warning("Không tìm thấy bản ghi phù hợp.")


# ==========================================
# 10. HISTORY CHART
# ==========================================

if not filtered_df.empty:

    st.divider()

    st.subheader("5. Biểu đồ lịch sử")

    chart_df = filtered_df.dropna(
        subset=["created_at"]
    ).copy()

    if not chart_df.empty:

        fig = px.bar(
            chart_df,
            x="created_at",
            y="interest",
            color="calculation_type",
            title="Tiền lãi theo từng lần tính toán",
            labels={
                "created_at": "Ngày thực hiện",
                "interest": "Tiền lãi (VNĐ)",
                "calculation_type": "Loại tính toán"
            },
            hover_data=[
                "principal",
                "future_value"
            ]
        )

        fig.update_layout(
            template="plotly_dark"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )


# ==========================================
# 11. CALCULATION DETAILS
# ==========================================

st.divider()

st.subheader("6. Chi tiết phép tính")

available_ids = filtered_df["id"].tolist()

if available_ids:

    selected_id = st.selectbox(
        "Chọn mã phép tính",
        options=available_ids
    )

    selected_record = history_df[
        history_df["id"].astype(str) == str(selected_id)
    ].iloc[0]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Vốn ban đầu",
        f"{selected_record['principal']:,.0f} VNĐ"
    )

    col2.metric(
        "Tiền lãi",
        f"{selected_record['interest']:,.0f} VNĐ"
    )

    col3.metric(
        "Giá trị tương lai",
        f"{selected_record['future_value']:,.0f} VNĐ"
    )

    st.write(
        f"**Loại tính toán:** "
        f"{selected_record['calculation_type']}"
    )

    st.write(
        f"**Lãi suất:** "
        f"{selected_record['interest_rate'] * 100:.2f}%/năm"
    )

    st.write(
        f"**Thời gian:** "
        f"{selected_record['duration']} năm"
    )

    st.write(
        f"**Ngày thực hiện:** "
        f"{selected_record['created_at']}"
    )

else:

    st.info("Không có bản ghi để hiển thị chi tiết.")


# ==========================================
# 12. EXPORT TO EXCEL
# ==========================================

st.divider()

st.subheader("7. Xuất dữ liệu")

if not filtered_df.empty:

    export_df = filtered_df.copy()

    export_df = export_df.rename(
        columns={
            "id": "ID",
            "calculation_type": "Calculation Type",
            "principal": "Principal (VND)",
            "interest_rate": "Interest Rate",
            "duration": "Duration (Years)",
            "interest": "Interest (VND)",
            "future_value": "Future Value (VND)",
            "created_at": "Created At"
        }
    )

    try:

        from io import BytesIO

        output = BytesIO()

        with pd.ExcelWriter(
            output,
            engine="openpyxl"
        ) as writer:

            export_df.to_excel(
                writer,
                index=False,
                sheet_name="Calculation History"
            )

        excel_data = output.getvalue()

        st.download_button(
            label="📥 Tải lịch sử dưới dạng Excel",
            data=excel_data,
            file_name="FinSave_Calculation_History.xlsx",
            mime=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            ),
            use_container_width=True
        )

    except Exception as e:

        st.error(
            f"Không thể tạo file Excel: {e}"
        )


# ==========================================
# 13. DELETE HISTORY
# ==========================================

st.divider()

st.subheader("8. Quản lý lịch sử")

with st.expander("🗑️ Xóa một phép tính"):

    if available_ids:

        delete_id = st.selectbox(
            "Chọn mã phép tính cần xóa",
            options=available_ids,
            key="delete_calculation_id"
        )

        confirm_delete = st.checkbox(
            "Tôi xác nhận muốn xóa bản ghi này."
        )

        if st.button(
            "Xóa bản ghi",
            disabled=not confirm_delete
        ):

            try:

                result = delete_calculation(
                    delete_id,
                    user_id=user_id
                )

                if result is False:
                    st.error("Không tìm thấy bản ghi hoặc không thể xóa.")
                else:
                    refresh_history()
                    st.success("Đã xóa bản ghi thành công.")
                    st.rerun()

            except Exception as e:

                st.error(
                    f"Không thể xóa bản ghi: {e}"
                )

    else:

        st.info("Không có bản ghi để xóa.")


with st.expander("⚠️ Xóa toàn bộ lịch sử"):

    st.warning(
        "Thao tác này sẽ xóa toàn bộ lịch sử tính toán "
        "của tài khoản hiện tại và không thể hoàn tác."
    )

    st.info(
        "Chức năng này cần hàm xóa toàn bộ lịch sử "
        "được triển khai trong database.py."
    )


# ==========================================
# 14. FOOTER
# ==========================================

st.divider()

st.caption(
    "FinSave – Calculation History | "
    "Dữ liệu chỉ hiển thị lịch sử thuộc tài khoản đang đăng nhập."
)
