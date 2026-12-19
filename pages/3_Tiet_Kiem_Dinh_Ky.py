
import streamlit as st
import pandas as pd
import plotly.express as px

from calculations import calculate_regular_savings
from database import save_calculation
from auth import is_logged_in, get_current_user


# =====================================================
# 1. CẤU HÌNH TRANG
# =====================================================

st.set_page_config(
    page_title="Tiết kiệm định kỳ | FinSave",
    page_icon="🏦",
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
    '<div class="main-title">🏦 Kế hoạch tiết kiệm định kỳ</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="description">'
    'Lập kế hoạch tích lũy tài sản bằng cách gửi tiết kiệm '
    'một khoản tiền cố định mỗi tháng.'
    '</div>',
    unsafe_allow_html=True
)

st.divider()


# =====================================================
# 4. GIẢI THÍCH CÔNG THỨC
# =====================================================

with st.expander("📘 Tìm hiểu công thức tính tiết kiệm định kỳ"):

    st.latex(
        r"FV = PMT \times "
        r"\frac{(1+i)^n-1}{i}"
    )

    st.write("""
    Trong đó:

    - FV: Tổng giá trị khoản tiết kiệm.
    - PMT: Số tiền gửi mỗi tháng.
    - i: Lãi suất tháng.
    - n: Tổng số tháng gửi tiền.

    Nếu gửi tiền vào đầu mỗi tháng, giá trị tương lai
    sẽ được nhân thêm với (1+i).
    """)

    st.info(
        "Công cụ giả định lãi suất ổn định trong suốt "
        "thời gian tiết kiệm và lãi được nhập vào vốn "
        "mỗi tháng."
    )


# =====================================================
# 5. NHẬP THÔNG TIN
# =====================================================

st.subheader("Thông tin kế hoạch tiết kiệm")

col1, col2 = st.columns(2)

with col1:

    monthly_deposit = st.number_input(
        "Số tiền gửi mỗi tháng (VNĐ)",
        min_value=0,
        value=5000000,
        step=500000,
        format="%d",
        key="regular_monthly_deposit"
    )

    annual_rate_percent = st.number_input(
        "Lãi suất (%/năm)",
        min_value=0.0,
        max_value=100.0,
        value=6.0,
        step=0.1,
        format="%.2f",
        key="regular_annual_rate"
    )

with col2:

    years = st.number_input(
        "Thời gian tiết kiệm (năm)",
        min_value=0,
        max_value=100,
        value=5,
        step=1,
        key="regular_years"
    )

    deposit_timing = st.selectbox(
        "Thời điểm gửi tiền",
        options=[
            "Cuối mỗi tháng",
            "Đầu mỗi tháng"
        ],
        key="regular_deposit_timing"
    )

    deposit_at_beginning = (
        deposit_timing == "Đầu mỗi tháng"
    )


# =====================================================
# 6. TÍNH TOÁN
# =====================================================

calculate_button = st.button(
    "🧮 Tính kế hoạch tiết kiệm",
    type="primary",
    use_container_width=True
)

if calculate_button:

    if monthly_deposit <= 0:
        st.error("Số tiền gửi mỗi tháng phải lớn hơn 0.")

    elif years <= 0:
        st.error("Thời gian tiết kiệm phải lớn hơn 0.")

    else:

        annual_rate = annual_rate_percent / 100

        months = years * 12

        result = calculate_regular_savings(
            monthly_deposit=monthly_deposit,
            annual_rate=annual_rate,
            months=months,
            deposit_at_beginning=deposit_at_beginning
        )

        st.session_state["regular_savings_result"] = result

        st.session_state["regular_savings_inputs"] = {
            "monthly_deposit": monthly_deposit,
            "annual_rate": annual_rate,
            "years": years,
            "deposit_at_beginning": deposit_at_beginning
        }


# =====================================================
# 7. HIỂN THỊ KẾT QUẢ
# =====================================================

result = st.session_state.get(
    "regular_savings_result"
)

if result:

    st.divider()

    st.subheader("📊 Kết quả kế hoạch tiết kiệm")

    col1, col2, col3 = st.columns(3)

    with col1:

        st.metric(
            "Tổng tiền đã gửi",
            f"{result['total_deposits']:,.0f} VNĐ"
        )

    with col2:

        st.metric(
            "Tổng tiền lãi",
            f"{result['interest']:,.0f} VNĐ"
        )

    with col3:

        st.metric(
            "Tổng tài sản",
            f"{result['future_value']:,.0f} VNĐ"
        )

    st.write(
        f"**Thời gian tiết kiệm:** {result['months']} tháng"
    )

    st.write(
        f"**Tiền gửi mỗi tháng:** "
        f"{result['monthly_deposit']:,.0f} VNĐ"
    )

    st.write(
        f"**Lãi suất năm:** {result['rate'] * 100:.2f}%"
    )


    # =================================================
    # 8. BẢNG CHI TIẾT
    # =================================================

    st.markdown("### Chi tiết kế hoạch")

    detail_df = pd.DataFrame({
        "Khoản mục": [
            "Tiền gửi mỗi tháng",
            "Tổng tiền gốc đã gửi",
            "Tiền lãi tích lũy",
            "Tổng tài sản cuối kỳ"
        ],
        "Giá trị (VNĐ)": [
            result["monthly_deposit"],
            result["total_deposits"],
            result["interest"],
            result["future_value"]
        ]
    })

    st.dataframe(
        detail_df,
        use_container_width=True,
        hide_index=True
    )


    # =================================================
    # 9. BIỂU ĐỒ TĂNG TRƯỞNG
    # =================================================

    st.markdown("### 📈 Biểu đồ tăng trưởng tài sản")

    inputs = st.session_state["regular_savings_inputs"]

    monthly_rate = inputs["annual_rate"] / 12

    months = result["months"]

    chart_data = []

    balance = 0.0
    total_deposited = 0.0

    chart_data.append({
        "Tháng": 0,
        "Tổng tiền gửi": 0,
        "Tiền lãi": 0,
        "Tổng tài sản": 0
    })

    for month in range(1, months + 1):

        if inputs["deposit_at_beginning"]:

            balance += inputs["monthly_deposit"]

            balance *= (1 + monthly_rate)

        else:

            balance *= (1 + monthly_rate)

            balance += inputs["monthly_deposit"]

        total_deposited += inputs["monthly_deposit"]

        interest = balance - total_deposited

        chart_data.append({
            "Tháng": month,
            "Tổng tiền gửi": total_deposited,
            "Tiền lãi": interest,
            "Tổng tài sản": balance
        })

    chart_df = pd.DataFrame(chart_data)

    fig = px.line(
        chart_df,
        x="Tháng",
        y=["Tổng tiền gửi", "Tổng tài sản"],
        markers=False,
        title="So sánh tiền gửi và tổng tài sản tích lũy"
    )

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0E1726",
        plot_bgcolor="#0E1726",
        font_color="white",
        legend_title="Chỉ tiêu"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


    # =================================================
    # 10. BẢNG TÍCH LŨY THEO NĂM
    # =================================================

    st.markdown("### 📅 Bảng tích lũy theo năm")

    yearly_data = []

    for year in range(1, inputs["years"] + 1):

        month_index = year * 12

        row = chart_df.iloc[month_index]

        yearly_data.append({
            "Năm": year,
            "Tổng tiền đã gửi": row["Tổng tiền gửi"],
            "Tiền lãi": row["Tiền lãi"],
            "Tổng tài sản": row["Tổng tài sản"]
        })

    yearly_df = pd.DataFrame(yearly_data)

    st.dataframe(
        yearly_df.style.format({
            "Tổng tiền đã gửi": "{:,.0f} VNĐ",
            "Tiền lãi": "{:,.0f} VNĐ",
            "Tổng tài sản": "{:,.0f} VNĐ"
        }),
        use_container_width=True,
        hide_index=True
    )


    # =================================================
    # 11. LƯU LỊCH SỬ
    # =================================================

    st.divider()

    st.subheader("💾 Lưu kế hoạch")

    if is_logged_in():

        user = get_current_user()

        if st.button(
            "Lưu vào lịch sử tính toán",
            use_container_width=True
        ):

            try:

                save_calculation(
                    user_id=user["id"],
                    calculation_type="regular_savings",
                    principal=result["total_deposits"],
                    interest_rate=result["rate"],
                    duration=result["months"] / 12,
                    interest=result["interest"],
                    future_value=result["future_value"]
                )

                st.success(
                    "Đã lưu kế hoạch vào lịch sử tài khoản!"
                )

            except Exception as error:

                st.error(
                    f"Không thể lưu kết quả: {error}"
                )

    else:

        st.info(
            "Bạn cần đăng nhập để lưu kế hoạch "
            "vào lịch sử tính toán."
        )


# =====================================================
# 12. CHÂN TRANG
# =====================================================

st.divider()

st.caption(
    "FinSave | Regular Savings Calculator | "
    "Kết quả chỉ mang tính chất tham khảo."
)
