
import streamlit as st
import pandas as pd

from database import init_db
from auth import (
    is_logged_in,
    get_current_user,
    show_auth_page,
    logout,
    is_admin,
    create_admin_from_secrets
)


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
# 2. INITIALIZE DATABASE AND ADMIN
# =====================================================

init_db()

try:
    create_admin_from_secrets()
except Exception as e:
    st.warning(
        "Không thể khởi tạo tài khoản Admin. "
        "Vui lòng kiểm tra cấu hình Streamlit Secrets."
    )


# =====================================================
# 3. DARK FINANCE DESIGN
# =====================================================

st.markdown("""
<style>

.stApp {
    background-color: #0b1120;
    color: #e5e7eb;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
}

[data-testid="stSidebar"] {
    background-color: #111827;
    border-right: 1px solid #263247;
}

h1, h2, h3, h4 {
    color: #f8fafc !important;
}

p, label, span {
    color: #cbd5e1;
}

[data-testid="stMetric"] {
    background-color: #172235;
    border: 1px solid #263750;
    padding: 20px;
    border-radius: 12px;
}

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

.stNumberInput input {
    background-color: #172235;
    color: white;
}

.stTextInput input {
    background-color: #172235;
    color: white;
}

hr {
    border-color: #263750;
}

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
    """Định dạng số tiền Việt Nam đồng."""
    return f"{value:,.0f} ₫".replace(",", ".")


def calculate_compound_interest(principal, rate, years):
    """Tính lãi kép theo năm."""

    future_value = principal * (
        (1 + rate / 100) ** years
    )

    interest = future_value - principal

    return interest, future_value


# =====================================================
# 5. SIDEBAR INFORMATION
# =====================================================

with st.sidebar:

    st.markdown("# 💰 FinSave")

    st.caption("SMART SAVINGS PLATFORM")

    st.divider()

    if is_logged_in():

        user = get_current_user()

        st.success(
            f"Đang đăng nhập: {user['username']}"
        )

        if is_admin():
            st.info("Quyền tài khoản: Admin")
        else:
            st.info("Quyền tài khoản: User")

        if st.button(
            "Đăng xuất",
            use_container_width=True,
            key="sidebar_logout"
        ):
            logout()

    else:

        st.warning("Bạn chưa đăng nhập.")

        st.caption(
            "Đăng nhập tại trang chủ để sử dụng "
            "các chức năng yêu cầu tài khoản."
        )

    st.divider()

    st.caption("FinSave Version 1.0")


# =====================================================
# 6. MAIN HEADER
# =====================================================

st.markdown("# 💰 FinSave")

st.markdown(
    "### Nền tảng tính toán và quản lý tiết kiệm thông minh"
)

st.write(
    "FinSave giúp bạn tính toán lãi suất, "
    "dự báo giá trị tiết kiệm trong tương lai "
    "và lập kế hoạch tài chính cá nhân."
)

st.divider()


# =====================================================
# 7. LOGIN AND REGISTER
# =====================================================

if not is_logged_in():

    st.markdown("## 🔐 Tài khoản FinSave")

    st.write(
        "Đăng nhập hoặc tạo tài khoản để sử dụng "
        "các chức năng quản lý tài chính cá nhân."
    )

    show_auth_page()

    st.divider()

else:

    user = get_current_user()

    st.markdown("## 👋 Xin chào!")

    col1, col2 = st.columns([3, 1])

    with col1:

        st.markdown(
            f"### Chào mừng trở lại, {user['username']}!"
        )

        if is_admin():
            st.success(
                "Bạn đang sử dụng tài khoản quản trị viên."
            )
        else:
            st.info(
                "Bạn đang sử dụng tài khoản người dùng."
            )

    with col2:

        if st.button(
            "Đăng xuất",
            use_container_width=True,
            key="main_logout"
        ):
            logout()

    st.divider()


# =====================================================
# 8. FINANCIAL TOOLS OVERVIEW
# =====================================================

st.markdown("## 📊 Các công cụ của FinSave")

tool_col1, tool_col2 = st.columns(2)

with tool_col1:

    st.markdown("""
    <div class="finsave-card">
        <h3>📈 Công cụ tính toán</h3>
        <p>• Tính lãi đơn</p>
        <p>• Tính lãi kép</p>
        <p>• Tiết kiệm định kỳ</p>
        <p>• So sánh các phương án tiết kiệm</p>
    </div>
    """, unsafe_allow_html=True)

with tool_col2:

    st.markdown("""
    <div class="finsave-card">
        <h3>🎯 Quản lý tài chính</h3>
        <p>• Mục tiêu tiết kiệm</p>
        <p>• Lịch sử tính toán</p>
        <p>• Quản lý tài khoản</p>
        <p>• Quản trị hệ thống</p>
    </div>
    """, unsafe_allow_html=True)


st.caption(
    "Chọn chức năng tương ứng tại thanh điều hướng bên trái."
)

st.divider()


# =====================================================
# 9. QUICK COMPOUND INTEREST CALCULATOR
# =====================================================

st.markdown("## 🧮 Công cụ tính lãi kép nhanh")

st.write(
    "Nhập số tiền gửi, lãi suất và thời gian "
    "để dự báo số tiền tiết kiệm."
)

col1, col2, col3 = st.columns(3)

with col1:

    principal = st.number_input(
        "Số tiền gửi ban đầu (VNĐ)",
        min_value=0,
        value=100000000,
        step=1000000,
        key="quick_principal"
    )

with col2:

    interest_rate = st.number_input(
        "Lãi suất (%/năm)",
        min_value=0.0,
        max_value=100.0,
        value=6.0,
        step=0.1,
        key="quick_rate"
    )

with col3:

    years = st.number_input(
        "Thời gian gửi (năm)",
        min_value=1,
        max_value=50,
        value=5,
        step=1,
        key="quick_years"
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

for year in range(int(years) + 1):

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
    use_container_width=True
)


st.caption(
    "Lưu ý: Kết quả mô phỏng giả định lãi suất cố định "
    "và nhập lãi hàng năm. Chưa tính thuế, phí "
    "hoặc điều kiện rút tiền trước hạn."
)


# =====================================================
# 11. QUICK GUIDE
# =====================================================

st.divider()

st.markdown("## 💡 Hướng dẫn sử dụng")

st.markdown("""
1. Chọn chức năng muốn sử dụng ở thanh điều hướng bên trái.
2. Nhập số tiền, lãi suất và thời gian phù hợp.
3. Xem kết quả tính toán và biểu đồ.
4. Đăng nhập để lưu và quản lý các mục tiêu tiết kiệm.
5. Tài khoản Admin có thể truy cập trang quản trị.
""")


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
