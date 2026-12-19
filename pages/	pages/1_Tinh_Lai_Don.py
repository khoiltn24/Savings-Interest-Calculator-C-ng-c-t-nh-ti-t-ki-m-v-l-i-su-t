
import streamlit as st
import pandas as pd
import plotly.express as px

from calculations import calculate_simple_interest
from database import save_calculation
from auth import is_logged_in, get_current_user


# =====================================================
# 1. CẤU HÌNH TRANG
# =====================================================

st.set_page_config(
    page_title="Tính lãi đơn | FinSave",
    page_icon="💰",
    layout="wide"
)


# =====================================================
# 2. GIAO DIỆN
# =====================================================

st.markdown("""
<style>
    .main-title {
        font-size: 32px;
        font-weight: 700;
        color: #35D07F;
    }

    .description {
        color: #AAB4C3;
        font-size: 15px;
    }

    .result-card {
        background-color: #142235;
        border: 1px solid #263B50;
        padding: 22px;
        border-radius: 12px;
        text-align: center;
    }

    .result-label {
        color: #AAB4C3;
        font-size: 14px;
    }

    .result-value {
        color: #35D07F;
        font-size: 25px;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)


# =====================================================
# 3. TIÊU ĐỀ
# =====================================================

st.markdown(
    '<div class="main-title">💰 Công cụ tính lãi đơn</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="description">'
    'Tính toán tiền lãi và tổng giá trị khoản tiết kiệm '
    'theo phương pháp lãi đơn.'
    '</div>',
    unsafe_allow_html=True
)

st.divider()


# =====================================================
# 4. GIẢI THÍCH CÔNG THỨC
# =====================================================

with st.expander("📘 Xem công thức tính lãi đơn"):

    st.latex(r"I = P \times r \times t")

    st.latex(r"FV = P + I")

    st.write("""
    Trong đó:

    - P: Số tiền gốc ban đầu.
    - r: Lãi suất hằng năm.
    - t: Thời gian gửi tính theo năm.
    - I: Tiền lãi nhận được.
    - FV: Tổng giá trị khoản tiết kiệm.
    """)


# =====================================================
# 5. NHẬP THÔNG TIN
# =====================================================

st.subheader("Nhập thông tin tiết kiệm")

col1, col2 = st.columns(2)

with col1:

    principal = st.number_input(
        "Số tiền gốc ban đầu (VNĐ)",
        min_value=0,
        value=100000000,
        step=1000000,
        format="%d"
    )

    annual_rate_percent = st.number_input(
        "Lãi suất (%/năm)",
        min_value=0.0,
        max_value=100.0,
        value=6.0,
        step=0.1,
        format="%.2f"
    )

with col2:

    duration = st.number_input(
        "Thời gian gửi (năm)",
        min_value=0.0,
        max_value=100.0,
        value=3.0,
        step=0.5
    )

    st.info(
        "FinSave sử dụng lãi suất do người dùng nhập. "
        "Đây không phải dữ liệu lãi suất ngân hàng trực tiếp."
    )


# =====================================================
# 6. TÍNH TOÁN
# =====================================================

calculate_button = st.button(
    "🧮 Tính lãi đơn",
    type="primary",
    use_container_width=True
)

if calculate_button:

    if principal <= 0:
        st.error("Số tiền gốc phải lớn hơn 0.")

    elif duration <= 0:
        st.error("Thời gian gửi phải lớn hơn 0.")

    else:

        annual_rate = annual_rate_percent / 100

        result = calculate_simple_interest(
            principal=principal,
            annual_rate=annual_rate,
            years=duration
        )

        st.session_state["simple_interest_result"] = result
        st.session_state["simple_interest_inputs"] = {
            "principal": principal,
            "rate": annual_rate,
            "duration": duration
        }

        st.success("Tính toán thành công!")


# =====================================================
# 7. HIỂN THỊ KẾT QUẢ
# =====================================================

result = st.session_state.get(
    "simple_interest_result"
)

if result:

    st.divider()

    st.subheader("📊 Kết quả tính toán")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Tiền gốc",
            f"{result['principal']:,.0f} VNĐ"
        )

    with col2:
        st.metric(
            "Tiền lãi",
            f"{result['interest']:,.0f} VNĐ",
            delta=f"{result['rate'] * 100:.2f}%/năm"
        )

    with col3:
        st.metric(
            "Tổng tiền nhận được",
            f"{result['future_value']:,.0f} VNĐ"
        )

    st.markdown("### Chi tiết khoản tiết kiệm")

    result_df = pd.DataFrame({
        "Khoản mục": [
            "Số tiền gốc",
            "Tiền lãi",
            "Tổng tiền nhận được"
        ],
        "Giá trị (VNĐ)": [
            result["principal"],
            result["interest"],
            result["future_value"]
        ]
    })

    st.dataframe(
        result_df,
        use_container_width=True,
        hide_index=True
    )


    # =================================================
    # 8. BIỂU ĐỒ TĂNG TRƯỞNG
    # =================================================

    st.markdown("### 📈 Biểu đồ tăng trưởng tài sản")

    years = [
        i / 12
        for i in range(
            int(result["years"] * 12) + 1
        )
    ]

    chart_data = pd.DataFrame({
        "Thời gian (năm)": years,
        "Giá trị tài sản": [
            result["principal"] * (
                1 + result["rate"] * year
            )
            for year in years
        ]
    })

    fig = px.line(
        chart_data,
        x="Thời gian (năm)",
        y="Giá trị tài sản",
        markers=True,
        title="Tăng trưởng khoản tiết kiệm theo lãi đơn"
    )

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0E1726",
        plot_bgcolor="#0E1726",
        font_color="white"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


    # =================================================
    # 9. LƯU LỊCH SỬ
    # =================================================

    st.divider()

    st.subheader("💾 Lưu kết quả")

    if is_logged_in():

        user = get_current_user()

        if st.button(
            "Lưu vào lịch sử tính toán",
            use_container_width=True
        ):

            try:
                save_calculation(
                    user_id=user["id"],
                    calculation_type="simple_interest",
                    principal=result["principal"],
                    interest_rate=result["rate"],
                    duration=result["years"],
                    interest=result["interest"],
                    future_value=result["future_value"]
                )

                st.success(
                    "Đã lưu kết quả vào lịch sử tài khoản!"
                )

            except Exception as error:
                st.error(
                    f"Không thể lưu kết quả: {error}"
                )

    else:

        st.info(
            "Bạn cần đăng nhập để lưu kết quả "
            "vào lịch sử tính toán."
        )


# =====================================================
# 10. CHÂN TRANG
# =====================================================

st.divider()

st.caption(
    "FinSave | Công cụ tính lãi đơn | "
    "Kết quả chỉ mang tính chất tham khảo."
)
