
import streamlit as st
import pandas as pd
import plotly.express as px

from calculations import compare_savings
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
# 2. PAGE HEADER
# ==========================================

st.title("📊 So Sánh Tiết Kiệm")
st.markdown(
    "So sánh lợi nhuận giữa các phương án gửi tiết kiệm "
    "để tìm ra lựa chọn phù hợp."
)

st.divider()


# ==========================================
# 3. GENERAL INPUTS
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
# 4. SAVINGS OPTIONS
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

savings_options = []

frequency_mapping = {
    "Hàng tháng": 12,
    "Hàng quý": 4,
    "Nửa năm": 2,
    "Hàng năm": 1
}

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
            value=[5.0, 5.5, 6.0, 6.5, 7.0][i],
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

    clean_name = bank_name.strip() or f"Phương án {i + 1}"

    savings_options.append({
        # Bổ sung bank để tương thích với calculations.py
        "bank": clean_name,

        # Giữ name để tương thích với phần hiển thị kết quả
        "name": clean_name,

        "annual_rate": annual_rate / 100,
        "compounds_per_year": frequency_mapping[frequency_label]
    })

    st.divider()


# ==========================================
# 5. CALCULATE COMPARISON
# ==========================================

if st.button(
    "🔍 So Sánh Các Phương Án",
    type="primary",
    use_container_width=True
):

    try:

        results = compare_savings(
            principal=principal,
            savings_options=savings_options,
            years=years,
            compounds_per_year=12
        )

        if not results:
            st.warning("Không có kết quả để so sánh.")
        else:
            st.session_state["comparison_results"] = results

            st.session_state["comparison_inputs"] = {
                "principal": principal,
                "years": years,
                "options": savings_options
            }

    except Exception as e:
        st.error(f"Không thể thực hiện so sánh: {e}")


# ==========================================
# 6. DISPLAY RESULTS
# ==========================================

if "comparison_results" in st.session_state:

    results = st.session_state["comparison_results"]

    st.divider()
    st.subheader("3. Kết quả so sánh")

    df = pd.DataFrame(results)

    if df.empty:
        st.warning("Không có dữ liệu kết quả.")
    else:

        # Chuẩn hóa tên phương án
        name_col = next(
            (
                c for c in ["name", "bank", "bank_name", "option"]
                if c in df.columns
            ),
            None
        )

        future_col = next(
            (
                c for c in [
                    "future_value",
                    "final_amount",
                    "total_amount",
                    "amount"
                ]
                if c in df.columns
            ),
            None
        )

        interest_col = next(
            (
                c for c in [
                    "interest",
                    "total_interest",
                    "interest_earned"
                ]
                if c in df.columns
            ),
            None
        )

        st.write("Bảng kết quả chi tiết:")

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

        if name_col and future_col:

            df[future_col] = pd.to_numeric(
                df[future_col],
                errors="coerce"
            )

            if interest_col:
                df[interest_col] = pd.to_numeric(
                    df[interest_col],
                    errors="coerce"
                )

            valid_df = df.dropna(subset=[future_col])

            if not valid_df.empty:

                best_option = valid_df.loc[
                    valid_df[future_col].idxmax()
                ]

                st.success(
                    f"Phương án có tổng tiền cao nhất: "
                    f"{best_option[name_col]}"
                )

                col1, col2 = st.columns(2)

                with col1:
                    st.metric(
                        "Tổng tiền nhận được cao nhất",
                        f"{best_option[future_col]:,.0f} VNĐ"
                    )

                if interest_col:
                    with col2:
                        st.metric(
                            "Tiền lãi cao nhất",
                            f"{best_option[interest_col]:,.0f} VNĐ"
                        )

                st.subheader("4. Biểu đồ so sánh")

                fig = px.bar(
                    valid_df,
                    x=name_col,
                    y=future_col,
                    text_auto=".2s",
                    title="Tổng tiền nhận được theo từng phương án",
                    labels={
                        name_col: "Phương án",
                        future_col: "Tổng tiền (VNĐ)"
                    }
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

                if interest_col:

                    fig_interest = px.bar(
                        valid_df,
                        x=name_col,
                        y=interest_col,
                        text_auto=".2s",
                        title="So sánh tiền lãi",
                        labels={
                            name_col: "Phương án",
                            interest_col: "Tiền lãi (VNĐ)"
                        }
                    )

                    fig_interest.update_layout(
                        template="plotly_dark"
                    )

                    st.plotly_chart(
                        fig_interest,
                        use_container_width=True
                    )

            else:
                st.warning("Không tìm thấy giá trị tổng tiền hợp lệ.")

        else:
            st.warning(
                "Kết quả chưa có đủ cột tên phương án và tổng tiền. "
                "Cần kiểm tra hàm compare_savings() trong calculations.py."
            )


# ==========================================
# 7. SAVE RESULTS
# ==========================================

if "comparison_results" in st.session_state:

    st.divider()
    st.subheader("5. Lưu kết quả")

    if is_logged_in():

        if st.button(
            "💾 Lưu kết quả vào lịch sử",
            use_container_width=True
        ):

            user = get_current_user()
            inputs = st.session_state["comparison_inputs"]

            try:

                for result in st.session_state["comparison_results"]:

                    result_name = result.get(
                        "name",
                        result.get(
                            "bank",
                            result.get("bank_name", "Phương án tiết kiệm")
                        )
                    )

                    future_value = result.get(
                        "future_value",
                        result.get(
                            "final_amount",
                            result.get(
                                "total_amount",
                                result.get("amount", 0)
                            )
                        )
                    )

                    interest = result.get(
                        "interest",
                        result.get(
                            "total_interest",
                            result.get("interest_earned", 0)
                        )
                    )

                    rate = result.get("annual_rate", 0)

                    save_calculation(
                        user_id=user["id"],
                        calculation_type=f"comparison: {result_name}",
                        principal=inputs["principal"],
                        interest_rate=rate,
                        duration=inputs["years"],
                        interest=interest,
                        future_value=future_value
                    )

                st.success("Đã lưu kết quả so sánh vào lịch sử!")

            except Exception as e:
                st.error(f"Lỗi khi lưu dữ liệu: {e}")

    else:
        st.info(
            "Vui lòng đăng nhập để lưu kết quả vào lịch sử tính toán."
        )


# ==========================================
# 8. FINANCIAL NOTE
# ==========================================

st.divider()

st.caption(
    "Lưu ý: Kết quả chỉ mang tính chất tham khảo. "
    "Lãi suất thực tế có thể thay đổi theo ngân hàng, kỳ hạn, "
    "điều kiện gửi tiền và chính sách sản phẩm."
)
