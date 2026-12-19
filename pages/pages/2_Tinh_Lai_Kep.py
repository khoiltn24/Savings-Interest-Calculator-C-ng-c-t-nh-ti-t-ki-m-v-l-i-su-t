
import streamlit as st
import pandas as pd
import plotly.express as px

from calculations import calculate_compound_interest
from database import save_calculation
from auth import is_logged_in, get_current_user


# =====================================================
# 1. CẤU HÌNH TRANG
# =====================================================

st.set_page_config(
    page_title="Tính lãi kép | FinSave",
    page_icon="📈",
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

    div[data-testid="stMetric"] {
        background-color: #142235;
        border: 1px solid #263B50;
        padding: 16px;
        border-radius: 12px;
    }
</style>
""", unsafe_allow_html=True)


# =====================================================
# 3. TIÊU ĐỀ
# =====================================================

st.markdown(
    '<div class="main-title">📈 Công cụ tính lãi kép</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="description">'
    'Khám phá sức mạnh của lãi kép và sự tăng trưởng '
    'của khoản tiết kiệm theo thời gian.'
    '</div>',
    unsafe_allow_html=True
)

st.divider()


# =====================================================
# 4. GIẢI THÍCH CÔNG THỨC
# =====================================================

with st.expander("📘 Xem công thức tính lãi kép"):

    st.latex(
        r"FV = P \left(1+\frac{r}{n}\right)^{nt}"
    )

    st.write("""
    Trong đó:

    - FV: Tổng giá trị khoản tiết kiệm.
    - P: Số tiền gốc ban đầu.
    - r: Lãi suất năm (dạng thập phân).
    - n: Số lần nhập lãi trong một năm.
    - t: Thời gian gửi tính theo năm.
    """)

    st.info(
        "Lãi kép giúp tiền lãi của các kỳ trước tiếp tục "
        "sinh ra tiền lãi trong những kỳ tiếp theo."
    )


# =====================================================
# 5. NHẬP THÔNG TIN
# =====================================================

st.subheader("Thông tin khoản tiết kiệm")

col1, col2 = st.columns(2)

with col1:

    principal = st.number_input(
        "Số tiền gốc ban đầu (VNĐ)",
        min_value=0,
        value=100000000,
        step=1000000,
        format="%d",
        key="compound_principal"
    )

    annual_rate_percent = st.number_input(
        "Lãi suất (%/năm)",
        min_value=0.0,
        max_value=100.0,
        value=6.0,
        step=0.1,
        format="%.2f",
        key="compound_rate"
    )

with col2:

    duration = st.number_input(
        "Thời gian gửi (năm)",
        min_value=0.0,
        max_value=100.0,
        value=3.0,
        step=0.5,
        key="compound_duration"
    )

    frequency_options = {
        "Hàng tháng": 12,
        "Hàng quý": 4,
        "6 tháng một lần": 2,
        "Hàng năm": 1
    }

    frequency_label = st.selectbox(
        "Tần suất nhập lãi",
        options=list(frequency_options.keys()),
        key="compound_frequency"
    )

    compounds_per_year = frequency_options[
        frequency_label
    ]


# =====================================================
# 6. TÍNH TOÁN
# =====================================================

calculate_button = st.button(
    "🧮 Tính lãi kép",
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

        result = calculate_compound_interest(
            principal=principal,
            annual_rate=annual_rate,
            years=duration,
            compounds_per_year=compounds_per_year
        )

        st.session_state["compound_result"] = result

        st.session_state["compound_frequency_label"] = (
            frequency_label
        )


# =====================================================
# 7. HIỂN THỊ KẾT QUẢ
# =====================================================

result = st.session_state.get("compound_result")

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
            delta=(
                f"{result['interest'] / result['principal'] * 100:.2f}% "
                "so với vốn gốc"
            )
        )

    with col3:
        st.metric(
            "Tổng tiền nhận được",
            f"{result['future_value']:,.0f} VNĐ"
        )

    st.write(
        "**Tần suất nhập lãi:** "
        + st.session_state["compound_frequency_label"]
    )

    st.write(
        f"**Lãi suất:** {result['rate'] * 100:.2f}%/năm"
    )

    st.write(
        f"**Thời gian:** {result['years']:.2f} năm"
    )


    # =================================================
    # 8. BẢNG CHI TIẾT
    # =================================================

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
    # 9. BIỂU ĐỒ TĂNG TRƯỞNG
    # =================================================

    st.markdown("### 📈 Biểu đồ tăng trưởng lãi kép")

    total_periods = int(
        result["years"] * result["compounds_per_year"]
    )

    chart_data = []

    for period in range(total_periods + 1):

        elapsed_years = (
            period / result["compounds_per_year"]
        )

        amount = result["principal"] * (
            1 + result["rate"] / result["compounds_per_year"]
        ) ** period

        chart_data.append({
            "Thời gian (năm)": elapsed_years,
            "Giá trị tài sản": amount
        })

    chart_df = pd.DataFrame(chart_data)

    fig = px.line(
        chart_df,
        x="Thời gian (năm)",
        y="Giá trị tài sản",
        markers=True,
        title="Tăng trưởng tài sản theo lãi kép"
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
    # 10. SO SÁNH LÃI ĐƠN VÀ LÃI KÉP
    # =================================================

    st.markdown("### ⚖️ So sánh lãi đơn và lãi kép")

    simple_interest = (
        result["principal"]
        * result["rate"]
        * result["years"]
    )

    simple_future_value = (
        result["principal"] + simple_interest
    )

    comparison_df = pd.DataFrame({
        "Phương pháp": [
            "Lãi đơn",
            "Lãi kép"
        ],
        "Tổng giá trị (VNĐ)": [
            simple_future_value,
            result["future_value"]
        ]
    })

    fig_comparison = px.bar(
        comparison_df,
        x="Phương pháp",
        y="Tổng giá trị (VNĐ)",
        color="Phương pháp",
        title="So sánh tổng tiền sau thời gian gửi"
    )

    fig_comparison.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0E1726",
        plot_bgcolor="#0E1726",
        font_color="white",
        showlegend=False
    )

    st.plotly_chart(
        fig_comparison,
        use_container_width=True
    )

    difference = (
        result["future_value"] - simple_future_value
    )

    st.info(
        f"Lãi kép tạo ra thêm {difference:,.0f} VNĐ "
        "so với lãi đơn trong cùng điều kiện."
    )


    # =================================================
    # 11. LƯU LỊCH SỬ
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
                    calculation_type="compound_interest",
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
# 12. CHÂN TRANG
# =====================================================

st.divider()

st.caption(
    "FinSave | Compound Interest Calculator | "
    "Kết quả chỉ mang tính chất tham khảo."
)
