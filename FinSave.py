import streamlit as st
import pandas as pd
import math

from database import init_db, get_dashboard_summary, get_recent_calculations


# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="FinSave | Quản lý tiết kiệm",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =====================================================
# 2. INITIALIZE DATABASE
# =====================================================

init_db()


# =====================================================
# 3. DARK FINANCE DESIGN
# =====================================================

st.markdown("""
<style>

/* Main background */
.stApp {
    background-color: #0b1120;
    color: #e5e7eb;
}

/* Main content */
.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background-color: #111827;
    border-right: 1px solid #263247;
}

/* Headings */
h1, h2, h3 {
    color: #f8fafc !important;
}

/* Text */
p, label, span {
    color: #cbd5e1;
}

/* Metric cards */
[data-testid="stMetric"] {
    background-color: #172235;
    border: 1px solid #263750;
    padding: 20px;
    border-radius: 12px;
}

/* Buttons */
.stButton > button {
    background-color: #2563eb;
    color: white;
    border-radius: 8px;
    border: none;
    padding: 10px 20px;
    font-weight: bold;
}

.stButton > button:hover {
    background-color: #1d4ed8;
    color: white;
}

/* Input fields */
.stNumberInput input {
    background-color: #172235;
    color: white;
}

/* Divider */
hr {
    border-color: #263750;
}

/* Custom cards */
.finsave-card {
    background-color: #172235;
    padding: 22px;
    border-radius: 12px;
    border: 1px solid #263750;
    margin-bottom: 12px;
}

.finsave-subtitle {
    color: #94a3b8;
    font-size: 14px;
}

.finsave-highlight {
    color: #38bdf8;
    font-weight: bold;
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# 4. HELPER FUNCTIONS
# =====================================================

def format_vnd(value):
    """Format number into Vietnamese currency."""
    return f"{value:,.0f} ₫".replace(",", ".")


def calculate_compound_interest(principal, rate, years):
    """Calculate compound interest with annual compounding."""

    future_value = principal * ((1 + rate / 100) ** years)
    interest = future_value - principal

    return interest, future_value


# =====================================================
# 5. SIDEBAR
# =====================================================

with st.sidebar:

    st.markdown("# 💰 FinSave")

    st.caption("SMART SAVINGS PLATFORM")

    st.divider()

    st.markdown("### MENU")

    st.markdown("""
    Trang chủ

    Các công cụ tính toán:

    - 📈 Tính lãi đơn
    - 💹 Tính lãi kép
    - 🗓️ Tiết kiệm định kỳ
    - ⚖️ So sánh tiết kiệm

    Quản lý tài chính:

    - 🎯 Mục tiêu tiết kiệm
    - 📜 Lịch sử tính toán
    - 🔐 Quản trị Admin
    """)

    st.divider()

    if st.session_state.get("admin_logged_in", False):
        st.success("Admin đang đăng nhập")
    else:
        st.info("Chế độ người dùng")

    st.caption("FinSave Version 1.0")


# =====================================================
# 6. HEADER
# =====================================================

st.markdown("# 💰 FinSave")

st.markdown(
    "### Nền tảng tính toán và quản lý tiết kiệm thông minh"
)

st.markdown("""
Chào mừng bạn đến với **FinSave**.

FinSave giúp bạn tính toán lãi suất, dự báo giá trị
tiết kiệm trong tương lai và lập kế hoạch tài chính cá nhân.
""")

st.divider()


# =====================================================
# 7. LOAD DASHBOARD DATA
# =====================================================

try:

    summary = get_dashboard_summary()

    total_calculations = summary.get("total_calculations", 0)
    total_principal = summary.get("total_principal", 0)
    total_interest = summary.get("total_interest", 0)
    total_future_value = summary.get("total_future_value", 0)

except Exception as e:

    st.error(f"Không thể tải dữ liệu tổng quan: {e}")

    total_calculations = 0
    total_principal = 0
    total_interest = 0
    total_future_value = 0


# =====================================================
# 8. FINANCIAL OVERVIEW
# =====================================================

st.markdown("## 📊 Tổng quan tài chính")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        label="Tổng lượt tính toán",
        value=f"{total_calculations:,}"
    )

with col2:
    st.metric(
        label="Tổng vốn đã tính",
        value=format_vnd(total_principal)
    )

with col3:
    st.metric(
        label="Tổng tiền lãi",
        value=format_vnd(total_interest)
    )

with col4:
    st.metric(
        label="Tổng giá trị tương lai",
        value=format_vnd(total_future_value)
    )


st.divider()


# =====================================================
# 9. QUICK COMPOUND INTEREST CALCULATOR
# =====================================================

st.markdown("## 🧮 Công cụ tính lãi kép nhanh")

st.write(
    "Thử nhập số tiền, lãi suất và thời gian gửi "
    "để dự báo số tiền tiết kiệm."
)

col1, col2, col3 = st.columns(3)

with col1:

    principal = st.number_input(
        "Số tiền gửi ban đầu (VNĐ)",
        min_value=0,
        value=100000000,
        step=1000000
    )

with col2:

    interest_rate = st.number_input(
        "Lãi suất (%/năm)",
        min_value=0.0,
        max_value=100.0,
        value=6.0,
        step=0.1
    )

with col3:

    years = st.number_input(
        "Thời gian gửi (năm)",
        min_value=1,
        max_value=50,
        value=5,
        step=1
    )


interest, future_value = calculate_compound_interest(
    principal,
    interest_rate,
    years
)

st.write("")

result1, result2, result3 = st.columns(3)

with result1:

    st.metric(
        "Vốn ban đầu",
        format_vnd(principal)
    )

with result2:

    st.metric(
        "Tiền lãi dự kiến",
        format_vnd(interest)
    )

with result3:

    st.metric(
        "Tổng tiền nhận được",
        format_vnd(future_value)
    )


# =====================================================
# 10. SAVINGS GROWTH CHART
# =====================================================

st.markdown("### 📈 Biểu đồ tăng trưởng tiết kiệm")

chart_data = []

for year in range(years + 1):

    amount = principal * (
        (1 + interest_rate / 100) ** year
    )

    chart_data.append({
        "Năm": f"Năm {year}",
        "Giá trị tiết kiệm": amount
    })


df_chart = pd.DataFrame(chart_data)

st.line_chart(
    df_chart.set_index("Năm"),
    y="Giá trị tiết kiệm",
    use_container_width=True
)


st.caption(
    "Lưu ý: Đây là kết quả mô phỏng với giả định "
    "lãi suất cố định và nhập lãi hàng năm. "
    "Chưa tính thuế, phí hoặc điều kiện rút tiền trước hạn."
)


st.divider()


# =====================================================
# 11. RECENT CALCULATIONS
# =====================================================

st.markdown("## 📜 Lịch sử tính toán gần đây")

try:

    recent_records = get_recent_calculations(5)

    if recent_records:

        df_history = pd.DataFrame(recent_records)

        display_columns = [
            "calculation_type",
            "principal",
            "interest",
            "future_value",
            "created_at"
        ]

        df_history = df_history[display_columns]

        df_history = df_history.rename(columns={
            "calculation_type": "Loại tính toán",
            "principal": "Vốn ban đầu",
            "interest": "Tiền lãi",
            "future_value": "Giá trị tương lai",
            "created_at": "Ngày thực hiện"
        })

        st.dataframe(
            df_history,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "Chưa có lịch sử tính toán. "
            "Hãy sử dụng các công cụ của FinSave để bắt đầu."
        )

except Exception:

    st.info(
        "Lịch sử tính toán sẽ xuất hiện sau khi "
        "hoàn thành chức năng lưu dữ liệu."
    )


# =====================================================
# 12. FOOTER
# =====================================================

st.divider()

col1, col2 = st.columns(2)

with col1:

    st.markdown("**💰 FinSave**")

    st.caption(
        "Công cụ tính toán và quản lý tiết kiệm cá nhân."
    )

with col2:

    st.markdown(
        "<div style='text-align:right;color:#64748b;'>"
        "FinSave © 2026 | Version 1.0"
        "</div>",
        unsafe_allow_html=True
    )
