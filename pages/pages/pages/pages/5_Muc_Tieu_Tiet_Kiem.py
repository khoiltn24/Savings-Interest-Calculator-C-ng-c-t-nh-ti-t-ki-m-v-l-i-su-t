
import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date

from calculations import (
    calculate_savings_goal,
    calculate_required_monthly_saving
)

from database import (
    add_savings_goal,
    get_savings_goals,
    update_savings_goal,
    delete_savings_goal
)

from auth import (
    is_logged_in,
    get_current_user,
    require_login
)


# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Mục Tiêu Tiết Kiệm | FinSave",
    page_icon="🎯",
    layout="wide"
)


# ==========================================
# 2. AUTHENTICATION
# ==========================================

if not is_logged_in():
    st.warning("Vui lòng đăng nhập để sử dụng chức năng này.")
    require_login()
    st.stop()

user = get_current_user()
user_id = user["id"]


# ==========================================
# 3. PAGE HEADER
# ==========================================

st.title("🎯 Mục Tiêu Tiết Kiệm")
st.markdown(
    "Thiết lập mục tiêu tài chính, theo dõi tiến độ "
    "và lập kế hoạch tiết kiệm."
)

st.divider()


# ==========================================
# 4. LOAD USER GOALS
# ==========================================

def load_goals():

    goals = get_savings_goals(user_id)

    if not goals:
        return pd.DataFrame()

    df = pd.DataFrame(goals)

    return df


goals_df = load_goals()


# ==========================================
# 5. DASHBOARD
# ==========================================

st.subheader("1. Tổng quan mục tiêu")

if not goals_df.empty:

    total_goals = len(goals_df)

    total_target = goals_df["target_amount"].sum()

    total_current = goals_df["current_amount"].sum()

    overall_progress = (
        total_current / total_target * 100
        if total_target > 0 else 0
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Tổng số mục tiêu",
        f"{total_goals}"
    )

    col2.metric(
        "Tổng số tiền mục tiêu",
        f"{total_target:,.0f} VNĐ"
    )

    col3.metric(
        "Đã tiết kiệm",
        f"{total_current:,.0f} VNĐ"
    )

    col4.metric(
        "Tiến độ tổng thể",
        f"{overall_progress:.1f}%"
    )

else:

    st.info(
        "Bạn chưa có mục tiêu tiết kiệm nào. "
        "Hãy tạo mục tiêu đầu tiên bên dưới."
    )


st.divider()


# ==========================================
# 6. CREATE NEW GOAL
# ==========================================

st.subheader("2. Tạo mục tiêu tiết kiệm")

with st.form("create_goal_form"):

    goal_name = st.text_input(
        "Tên mục tiêu",
        placeholder="Ví dụ: Mua xe, mua nhà, du lịch..."
    )

    col1, col2 = st.columns(2)

    with col1:

        target_amount = st.number_input(
            "Số tiền mục tiêu (VNĐ)",
            min_value=100000.0,
            value=100000000.0,
            step=1000000.0,
            format="%.0f"
        )

    with col2:

        current_amount = st.number_input(
            "Số tiền hiện có (VNĐ)",
            min_value=0.0,
            value=0.0,
            step=1000000.0,
            format="%.0f"
        )

    deadline = st.date_input(
        "Ngày muốn hoàn thành",
        value=date(date.today().year + 1, date.today().month, 1)
    )

    submitted = st.form_submit_button(
        "➕ Tạo mục tiêu",
        use_container_width=True
    )

    if submitted:

        if not goal_name.strip():

            st.error("Vui lòng nhập tên mục tiêu.")

        elif target_amount <= 0:

            st.error("Số tiền mục tiêu phải lớn hơn 0.")

        elif current_amount > target_amount:

            st.error(
                "Số tiền hiện có không được lớn hơn số tiền mục tiêu."
            )

        elif deadline <= date.today():

            st.error("Ngày hoàn thành phải nằm trong tương lai.")

        else:

            try:

                add_savings_goal(
                    user_id=user_id,
                    goal_name=goal_name.strip(),
                    target_amount=target_amount,
                    current_amount=current_amount,
                    deadline=deadline.isoformat()
                )

                st.success("Đã tạo mục tiêu tiết kiệm thành công!")

                st.rerun()

            except Exception as e:

                st.error(f"Không thể tạo mục tiêu: {e}")


st.divider()


# ==========================================
# 7. DISPLAY GOALS
# ==========================================

st.subheader("3. Danh sách mục tiêu")

goals_df = load_goals()

if not goals_df.empty:

    for _, goal in goals_df.iterrows():

        goal_id = int(goal["id"])

        goal_name = goal["goal_name"]

        target = float(goal["target_amount"])

        current = float(goal["current_amount"])

        deadline_value = str(goal["deadline"])

        progress = (
            min(current / target, 1.0)
            if target > 0 else 0
        )

        with st.container(border=True):

            st.markdown(f"### 🎯 {goal_name}")

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Mục tiêu",
                f"{target:,.0f} VNĐ"
            )

            col2.metric(
                "Đã tiết kiệm",
                f"{current:,.0f} VNĐ"
            )

            col3.metric(
                "Còn thiếu",
                f"{max(target - current, 0):,.0f} VNĐ"
            )

            st.progress(progress)

            st.caption(
                f"Tiến độ: {progress * 100:.1f}% | "
                f"Hạn hoàn thành: {deadline_value}"
            )

            if current >= target:

                st.success("🎉 Bạn đã hoàn thành mục tiêu!")

            else:

                # Calculate remaining months
                deadline_date = date.fromisoformat(deadline_value)

                today = date.today()

                remaining_months = max(
                    (deadline_date.year - today.year) * 12
                    + deadline_date.month - today.month,
                    1
                )

                remaining_amount = target - current

                required_monthly = (
                    calculate_required_monthly_saving(
                        target_amount=target,
                        current_amount=current,
                        months=remaining_months
                    )
                )

                st.info(
                    f"Bạn cần tiết kiệm khoảng "
                    f"**{required_monthly:,.0f} VNĐ/tháng** "
                    f"để đạt mục tiêu đúng hạn."
                )

            # Update goal
            with st.expander("✏️ Cập nhật mục tiêu"):

                with st.form(f"update_goal_{goal_id}"):

                    new_current = st.number_input(
                        "Số tiền hiện có mới (VNĐ)",
                        min_value=0.0,
                        max_value=target,
                        value=current,
                        step=1000000.0,
                        format="%.0f",
                        key=f"current_{goal_id}"
                    )

                    update_button = st.form_submit_button(
                        "Cập nhật số tiền"
                    )

                    if update_button:

                        try:

                            update_savings_goal(
                                goal_id=goal_id,
                                current_amount=new_current,
                                user_id=user_id
                            )

                            st.success("Đã cập nhật mục tiêu.")

                            st.rerun()

                        except Exception as e:

                            st.error(
                                f"Không thể cập nhật: {e}"
                            )

            # Delete goal
            with st.expander("🗑️ Xóa mục tiêu"):

                confirm_delete = st.checkbox(
                    "Tôi xác nhận muốn xóa mục tiêu này.",
                    key=f"confirm_delete_{goal_id}"
                )

                if st.button(
                    "Xóa mục tiêu",
                    key=f"delete_{goal_id}",
                    disabled=not confirm_delete
                ):

                    try:

                        delete_savings_goal(
                            goal_id=goal_id,
                            user_id=user_id
                        )

                        st.success("Đã xóa mục tiêu.")

                        st.rerun()

                    except Exception as e:

                        st.error(
                            f"Không thể xóa mục tiêu: {e}"
                        )


else:

    st.info("Chưa có mục tiêu nào để hiển thị.")


st.divider()


# ==========================================
# 8. SAVINGS GOAL CALCULATOR
# ==========================================

st.subheader("4. Máy tính mục tiêu tiết kiệm")

st.markdown(
    "Sử dụng công cụ này để xác định số tiền cần tiết kiệm "
    "để đạt được mục tiêu tài chính."
)

col1, col2 = st.columns(2)

with col1:

    calculator_target = st.number_input(
        "Số tiền muốn đạt được (VNĐ)",
        min_value=100000.0,
        value=200000000.0,
        step=1000000.0,
        format="%.0f",
        key="calculator_target"
    )

with col2:

    calculator_current = st.number_input(
        "Số tiền đang có (VNĐ)",
        min_value=0.0,
        value=50000000.0,
        step=1000000.0,
        format="%.0f",
        key="calculator_current"
    )

months = st.number_input(
    "Thời gian tiết kiệm (tháng)",
    min_value=1,
    max_value=600,
    value=24,
    step=1
)

if st.button(
    "🧮 Tính số tiền cần tiết kiệm",
    type="primary",
    use_container_width=True
):

    if calculator_current >= calculator_target:

        st.success(
            "Bạn đã đạt hoặc vượt mục tiêu tiết kiệm!"
        )

    else:

        result = calculate_savings_goal(
            target_amount=calculator_target,
            current_amount=calculator_current,
            monthly_saving=0
        )

        monthly_required = calculate_required_monthly_saving(
            target_amount=calculator_target,
            current_amount=calculator_current,
            months=months
        )

        remaining = calculator_target - calculator_current

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Số tiền còn thiếu",
            f"{remaining:,.0f} VNĐ"
        )

        col2.metric(
            "Cần tiết kiệm mỗi tháng",
            f"{monthly_required:,.0f} VNĐ"
        )

        col3.metric(
            "Thời gian",
            f"{months} tháng"
        )

        st.success(
            "Hãy duy trì khoản tiết kiệm hàng tháng "
            "để đạt mục tiêu đúng thời hạn."
        )


# ==========================================
# 9. GOAL COMPARISON CHART
# ==========================================

goals_df = load_goals()

if not goals_df.empty:

    st.divider()

    st.subheader("5. Biểu đồ tiến độ mục tiêu")

    chart_df = goals_df.copy()

    chart_df["progress"] = (
        chart_df["current_amount"]
        / chart_df["target_amount"]
        * 100
    ).clip(upper=100)

    fig = px.bar(
        chart_df,
        x="goal_name",
        y="progress",
        text="progress",
        title="Tiến độ hoàn thành các mục tiêu",
        labels={
            "goal_name": "Mục tiêu",
            "progress": "Tiến độ (%)"
        }
    )

    fig.update_traces(
        texttemplate="%{text:.1f}%",
        textposition="outside"
    )

    fig.update_layout(
        template="plotly_dark",
        yaxis_range=[0, 110]
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# ==========================================
# 10. FINANCIAL NOTE
# ==========================================

st.divider()

st.caption(
    "Lưu ý: Số tiền tiết kiệm hàng tháng được tính theo phương pháp "
    "chia đều số tiền còn thiếu cho số tháng còn lại. "
    "Công cụ chưa tính lãi suất tiền gửi hoặc lợi nhuận đầu tư."
)
