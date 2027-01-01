import os
import streamlit as st
import pandas as pd

from google import genai
from google.genai import types

from database import (
    init_db,
    get_dashboard_summary,
    get_recent_calculations
)

from auth import (
    is_logged_in,
    get_current_user,
    show_auth_page,
    logout,
    is_admin
)

# =====================================================
# 0. GEMINI API CONFIGURATION
# =====================================================

GEMINI_MODEL = "gemini-3.5-flash-lite"


def get_gemini_api_key():
    # Ưu tiên Streamlit Secrets, sau đó đến biến môi trường
    try:
        if "GEMINI_API_KEY" in st.secrets and st.secrets["GEMINI_API_KEY"]:
            return st.secrets["GEMINI_API_KEY"]
    except Exception:
        pass
    return os.getenv("GEMINI_API_KEY", "")


def ask_finsave_chatbot(messages, user_context=""):
    api_key = get_gemini_api_key()
    if not api_key:
        return (
            "Chưa cấu hình `GEMINI_API_KEY`. Hãy thêm key vào Streamlit Secrets "
            "hoặc biến môi trường rồi khởi động lại ứng dụng."
        )

    client = genai.Client(api_key=api_key)

    system_instruction = (
        "Bạn là FinSave AI Chatbot — trợ lý tài chính cá nhân thông minh, "
        "trả lời ngắn gọn, rõ ràng bằng tiếng Việt. Hỗ trợ tính toán tiết kiệm, "
        "lãi kép, trả góp, lập kế hoạch mục tiêu tài chính và giải thích rủi ro."
    )
    if user_context:
        system_instruction += f"\nNgữ cảnh người dùng hiện tại: {user_context}"

    contents = []
    for msg in messages:
        role = "model" if msg["role"] == "assistant" else "user"
        contents.append(
            types.Content(
                role=role,
                parts=[types.Part.from_text(text=msg["content"])]
            )
        )

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.5,
        ),
    )
    return response.text or "Không nhận được nội dung phản hồi từ Gemini."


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
# 2. INITIALIZE LOCAL STORAGE
# =====================================================

init_db()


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

.stNumberInput input,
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
    return f"{value:,.0f} ₫".replace(",", ".")


def calculate_compound_interest(principal, rate, years):
    future_value = principal * (
        (1 + rate / 100) ** years
    )
    interest = future_value - principal
    return interest, future_value


# =====================================================
# 5. SIDEBAR
# =====================================================

with st.sidebar:

    st.markdown("# 💰 FinSave")
    st.caption("SMART SAVINGS PLATFORM")

    st.divider()

    if is_logged_in():

        user = get_current_user()

        st.success(f"Xin chào, {user['username']}")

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
        st.caption("Đăng nhập để quản lý tài chính cá nhân.")

    st.divider()

    st.caption("FinSave Version 2.0")


# =====================================================
# 6. HEADER
# =====================================================

st.markdown("# 💰 FinSave")

st.markdown(
    "### Nền tảng tính toán và quản lý tiết kiệm thông minh"
)

st.write("""
FinSave giúp bạn tính toán lãi suất, dự báo giá trị
tiết kiệm trong tương lai và lập kế hoạch tài chính cá nhân.
""")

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

else:

    user = get_current_user()

    st.markdown("## 👋 Xin chào!")

    col1, col2 = st.columns([3, 1])

    with col1:

        st.markdown(
            f"### Chào mừng trở lại, {user['username']}!"
        )

        if is_admin():
            st.success("Bạn đang sử dụng tài khoản Admin.")
        else:
            st.info("Bạn đang sử dụng tài khoản User.")

    with col2:

        if st.button(
            "Đăng xuất",
            use_container_width=True,
            key="main_logout"
        ):
            logout()

    st.divider()


# =====================================================
# 8. TOOL OVERVIEW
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
        <p>• Quản trị Admin</p>
        <p>• FinSave AI Chatbot</p>
    </div>
    """, unsafe_allow_html=True)

st.caption(
    "Chọn chức năng tại thanh điều hướng bên trái."
)

st.divider()


# =====================================================
# 9. DASHBOARD SUMMARY
# =====================================================

st.markdown("## 📊 Tổng quan tài chính")

if is_logged_in():

    user = get_current_user()

    summary = get_dashboard_summary(
        user_id=user["id"]
    )

else:

    summary = {
        "total_calculations": 0,
        "total_principal": 0,
        "total_interest": 0,
        "total_future_value": 0
    }

c1, c2, c3, c4 = st.columns(4)

with c1:
    st.metric(
        "Tổng lượt tính toán",
        f"{summary['total_calculations']:,}"
    )

with c2:
    st.metric(
        "Tổng vốn đã tính",
        format_vnd(summary["total_principal"])
    )

with c3:
    st.metric(
        "Tổng tiền lãi",
        format_vnd(summary["total_interest"])
    )

with c4:
    st.metric(
        "Giá trị tương lai",
        format_vnd(summary["total_future_value"])
    )


# =====================================================
# 10. QUICK COMPOUND CALCULATOR
# =====================================================

st.divider()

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

result1, result2, result3 = st.columns(3)

with result1:
    st.metric("Vốn ban đầu", format_vnd(principal))

with result2:
    st.metric("Tiền lãi dự kiến", format_vnd(interest))

with result3:
    st.metric("Tổng tiền nhận được", format_vnd(future_value))


# =====================================================
# 11. GROWTH CHART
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
    "Kết quả mô phỏng giả định lãi suất cố định "
    "và nhập lãi hàng năm. Chưa tính thuế, phí "
    "hoặc điều kiện rút tiền trước hạn."
)


# =====================================================
# 12. RECENT HISTORY
# =====================================================

st.divider()

st.markdown("## 📜 Lịch sử tính toán gần đây")

if is_logged_in():

    user = get_current_user()

    recent_records = get_recent_calculations(
        limit=5,
        user_id=user["id"]
    )

    if recent_records:

        df_history = pd.DataFrame(recent_records)

        columns = [
            "calculation_type",
            "principal",
            "interest",
            "future_value",
            "created_at"
        ]

        df_history = df_history[columns]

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

        st.info("Bạn chưa có lịch sử tính toán.")

else:

    st.info("Đăng nhập để xem lịch sử tính toán.")


# =====================================================
# 12B. FINSAVE AI CHATBOT
# =====================================================

st.divider()

st.markdown("## 🤖 FinSave AI Chatbot")
st.caption(f"Trợ lý tài chính cá nhân của bạn • Model: `{GEMINI_MODEL}`")

if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []

if st.button("🗑️ Xóa cuộc trò chuyện", key="clear_chat_home"):
    st.session_state.chat_messages = []
    st.rerun()

for msg in st.session_state.chat_messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

prompt = st.chat_input("Bạn muốn hỏi FinSave AI điều gì?")

if prompt:
    st.session_state.chat_messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    user_ctx = ""
    if is_logged_in():
        u = get_current_user()
        user_ctx = (
            f"user={u['username']}, tổng vốn={format_vnd(summary['total_principal'])}, "
            f"giá trị tương lai={format_vnd(summary['total_future_value'])}"
        )

    with st.chat_message("assistant"):
        with st.spinner("Đang phân tích..."):
            try:
                reply = ask_finsave_chatbot(
                    st.session_state.chat_messages,
                    user_context=user_ctx
                )
                st.markdown(reply)
                st.session_state.chat_messages.append({"role": "assistant", "content": reply})
            except Exception as e:
                err_text = f"Lỗi Gemini API: {e}"
                st.error(err_text)
                st.session_state.chat_messages.append({"role": "assistant", "content": err_text})


# =====================================================
# 13. GUIDE
# =====================================================

st.divider()

st.markdown("## 💡 Hướng dẫn sử dụng")

st.markdown("""
1. Đăng ký tài khoản FinSave.
2. Đăng nhập để sử dụng các chức năng.
3. Chọn công cụ tính toán ở thanh điều hướng.
4. Nhập số tiền, lãi suất và thời gian.
5. Xem kết quả và biểu đồ.
6. Quản lý lịch sử và mục tiêu tiết kiệm.
7. Admin có thể quản lý tài khoản và lãi suất.
""")


# =====================================================
# 14. FOOTER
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
        "FinSave © 2026 | Version 2.0"
        "</div>",
        unsafe_allow_html=True
    )
