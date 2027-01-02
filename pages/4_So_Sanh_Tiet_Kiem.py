
import streamlit as st
import pandas as pd
import plotly.express as px

from database import save_calculation
from auth import is_logged_in, get_current_user


# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="So Sánh Tiết Kiệm | FinSave",
    page_icon="📊",
    layout="wide"
)


# ==========================================
# 2. CALCULATION FUNCTION
# ==========================================

def calculate_savings(principal, annual_rate, years, frequency):
    """
    Tính lãi kép:
    A = P * (1 + r/m)^(m*t)
    """

    periods = frequency * years

    future_value = principal * (
        1 + annual_rate / frequency
    ) ** periods

    interest = future_value - principal

    return {
        "future_value": future_value,
        "interest": interest
    }


# ==========================================
# 3. PAGE HEADER
# ==========================================

st.title("📊 So Sánh Tiết Kiệm")

st.markdown(
    """
    So sánh lợi nhuận giữa các phương án gửi tiết kiệm
    để tìm ra lựa chọn phù hợp với mục tiêu tài chính của bạn.
    """
)

st.divider()


# ==========================================
# 4. GENERAL INPUTS
# ==========================================

st.subheader("1. Thông tin khoản tiền gửi")

col1, col2 = st.columns(2)

with col1:
    principal = st.number_input(
        "Số tiền gửi ban đầu (VNĐ)",
        min_value=100000.0,
        value=100000000.0,
        step=1000000.0,
        format="%.0f"
    )

with col2:
    years = st.number_input(
        "Thời gian gửi (năm)",
        min_value=1,
        max_value=50,
        value=3,
        step=1
    )


st.divider()


# ==========================================
# 5. SAVINGS OPTIONS
# ==========================================

st.subheader("2. Nhập các phương án tiết kiệm")

st.caption(
    "Bạn có thể so sánh từ 2 đến 5 phương án. "
    "Lãi suất được nhập theo đơn vị %/năm."
)

number_of_options = st.slider(
    "Số phương án muốn so sánh",
    min_value=2,
    max_value=5,
    value=3
)

frequency_mapping = {
    "Hàng tháng": 12,
    "Hàng quý": 4,
    "Nửa năm": 2,
    "Hàng năm": 1
}

savings_options = []

default_rates = [5.0, 5.5, 6.0, 6.5, 7.0]

for i in range(number_of_options):

    st.markdown(f"### Phương án {i + 1}")

    col1, col2, col3 = st.columns(3)

    with col1:
        bank_name = st.text_input(
            "Tên ngân hàng / phương án",
            value=f"Ngân hàng {i + 1}",
            key=f"bank_name_{i}"
        )

    with col2:
        annual_rate = st.number_input(
            "Lãi suất (%/năm)",
            min_value=0.0,
            max_value=100.0,
            value=default_rates[i],
            step=0.1,
            key=f"annual_rate_{i}"
        )

    with col3:
        frequency_label = st.selectbox(
            "Tần suất ghép lãi",
            options=list(frequency_mapping.keys()),
            index=0,
            key=f"frequency_{i}"
        )

    savings_options.append({
        "name": bank_name.strip() or f"Phương án {i + 1}",
        "bank": bank_name.strip() or f"Phương án {i + 1}",
        "annual_rate": annual_rate / 100,
        "rate": annual_rate / 100,
        "frequency": frequency_mapping[frequency_label],
        "compounds_per_year": frequency_mapping[frequency_label]
    })

    st.divider()


# ==========================================
# 6. CALCULATE COMPARISON
# ==========================================

if st.button(
    "🔍 So Sánh Các Phương Án",
    type="primary",
    use_container_width=True
):

    try:

        results = []

        for option in savings_options:

            calculation = calculate_savings(
                principal=principal,
                annual_rate=option["annual_rate"],
                years=years,
                frequency=option["frequency"]
            )

            results.append({
                "Ngân hàng / Phương án": option["name"],
                "Lãi suất (%/năm)": option["annual_rate"] * 100,
                "Ghép lãi (lần/năm)": option["frequency"],
                "Tiền gốc (VNĐ)": principal,
                "Tiền lãi (VNĐ)": calculation["interest"],
                "Tổng tiền (VNĐ)": calculation["future_value"],
                "rate": option["rate"],
                "annual_rate": option["annual_rate"],
                "bank": option["bank"],
                "future_value": calculation["future_value"],
                "interest": calculation["interest"]
            })

        st.session_state["comparison_results"] = results

        st.session_state["comparison_inputs"] = {
            "principal": principal,
            "years": years
        }

        st.session_state["comparison_done"] = True

    except Exception as e:
        st.error(f"Không thể thực hiện so sánh: {e}")


# ==========================================
# 7. DISPLAY RESULTS
# ==========================================

if st.session_state.get("comparison_done", False):

    results = st.session_state["comparison_results"]

    df = pd.DataFrame(results)

    st.divider()
    st.subheader("3. Kết quả so sánh")

    display_columns = [
        "Ngân hàng / Phương án",
        "Lãi suất (%/năm)",
        "Ghép lãi (lần/năm)",
        "Tiền gốc (VNĐ)",
        "Tiền lãi (VNĐ)",
        "Tổng tiền (VNĐ)"
    ]

    st.dataframe(
        df[display_columns].style.format({
            "Lãi suất (%/năm)": "{:.2f}%",
            "Tiền gốc (VNĐ)": "{:,.0f}",
            "Tiền lãi (VNĐ)": "{:,.0f}",
            "Tổng tiền (VNĐ)": "{:,.0f}"
        }),
        use_container_width=True,
        hide_index=True
    )


    # ======================================
    # BEST OPTION
    # ======================================

    best_index = df["future_value"].idxmax()
    best_option = df.loc[best_index]

    st.success(
        f"🏆 Phương án tốt nhất: "
        f"{best_option['Ngân hàng / Phương án']}"
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Tổng tiền nhận được",
            f"{best_option['future_value']:,.0f} VNĐ"
        )

    with col2:
        st.metric(
            "Tiền lãi nhận được",
            f"{best_option['interest']:,.0f} VNĐ"
        )

    with col3:
        st.metric(
            "Lãi suất năm",
            f"{best_option['Lãi suất (%/năm)']:.2f}%"
        )


    # ======================================
    # TOTAL AMOUNT CHART
    # ======================================

    st.divider()
    st.subheader("4. Biểu đồ so sánh tổng tiền")

    fig = px.bar(
        df,
        x="Ngân hàng / Phương án",
        y="Tổng tiền (VNĐ)",
        text_auto=",.0f",
        title="Tổng tiền nhận được theo từng phương án"
    )

    fig.update_layout(
        template="plotly_dark",
        xaxis_title="Phương án tiết kiệm",
        yaxis_title="Tổng tiền (VNĐ)"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


    # ======================================
    # INTEREST CHART
    # ======================================

    st.subheader("5. Biểu đồ so sánh tiền lãi")

    fig_interest = px.bar(
        df,
        x="Ngân hàng / Phương án",
        y="Tiền lãi (VNĐ)",
        text_auto=",.0f",
        title="Tiền lãi nhận được theo từng phương án"
    )

    fig_interest.update_layout(
        template="plotly_dark",
        xaxis_title="Phương án tiết kiệm",
        yaxis_title="Tiền lãi (VNĐ)"
    )

    st.plotly_chart(
        fig_interest,
        use_container_width=True
    )


    # ======================================
    # 6. SAVE RESULTS
    # ======================================

    st.divider()
    st.subheader("6. Lưu kết quả")

    if is_logged_in():

        if st.button(
            "💾 Lưu kết quả vào lịch sử",
            use_container_width=True
        ):

            user = get_current_user()

            try:

                if not user or not user.get("id"):
                    st.error("Không xác định được tài khoản người dùng.")
                else:

                    inputs = st.session_state["comparison_inputs"]

                    for result in results:

                        save_calculation(
                            user_id=user["id"],
                            calculation_type=(
                                "comparison: "
                                + result["Ngân hàng / Phương án"]
                            ),
                            principal=inputs["principal"],
                            interest_rate=result["annual_rate"],
                            duration=inputs["years"],
                            interest=result["interest"],
                            future_value=result["future_value"]
                        )

                    st.success(
                        "Đã lưu tất cả phương án vào lịch sử FinSave!"
                    )

            except Exception as e:
                st.error(f"Lỗi khi lưu dữ liệu: {e}")

    else:

        st.info(
            "Vui lòng đăng nhập để lưu kết quả vào lịch sử tính toán."
        )


# ==========================================
# 7. FINANCIAL NOTE
# ==========================================

st.divider()

st.caption(
    "Lưu ý: Kết quả chỉ mang tính chất tham khảo. "
    "Lãi suất thực tế có thể thay đổi theo ngân hàng, kỳ hạn, "
    "điều kiện gửi tiền và chính sách sản phẩm. "
    "Mô hình trên giả định lãi được nhập gốc theo tần suất đã chọn."
)
