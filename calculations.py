
from datetime import date
import math


# =====================================================
# 1. KIỂM TRA DỮ LIỆU ĐẦU VÀO
# =====================================================

def validate_inputs(principal, rate, years):
    """
    Kiểm tra số tiền gốc, lãi suất và thời gian.
    """

    if principal < 0:
        raise ValueError("Số tiền gốc không được âm.")

    if rate < 0:
        raise ValueError("Lãi suất không được âm.")

    if years < 0:
        raise ValueError("Thời gian không được âm.")

    return True


# =====================================================
# 2. TÍNH LÃI ĐƠN
# =====================================================

def calculate_simple_interest(principal, annual_rate, years):
    """
    Công thức:
    I = P * r * t
    FV = P + I

    P: Số tiền gốc
    r: Lãi suất năm (dạng thập phân)
    t: Số năm
    """

    validate_inputs(principal, annual_rate, years)

    interest = principal * annual_rate * years
    future_value = principal + interest

    return {
        "principal": principal,
        "interest": interest,
        "future_value": future_value,
        "rate": annual_rate,
        "years": years
    }


# =====================================================
# 3. TÍNH LÃI KÉP
# =====================================================

def calculate_compound_interest(
    principal,
    annual_rate,
    years,
    compounds_per_year=12
):
    """
    Công thức:
    FV = P * (1 + r/n)^(n*t)

    n: Số lần nhập lãi trong một năm
    """

    validate_inputs(principal, annual_rate, years)

    if compounds_per_year <= 0:
        raise ValueError("Số lần nhập lãi phải lớn hơn 0.")

    future_value = principal * (
        1 + annual_rate / compounds_per_year
    ) ** (compounds_per_year * years)

    interest = future_value - principal

    return {
        "principal": principal,
        "interest": interest,
        "future_value": future_value,
        "rate": annual_rate,
        "years": years,
        "compounds_per_year": compounds_per_year
    }


# =====================================================
# 4. TÍNH TIẾT KIỆM ĐỊNH KỲ
# =====================================================

def calculate_regular_savings(
    monthly_deposit,
    annual_rate,
    months,
    deposit_at_beginning=False
):
    """
    Tính giá trị tương lai khi gửi tiết kiệm mỗi tháng.

    Công thức gửi cuối tháng:
    FV = PMT * [((1+i)^n - 1) / i]

    PMT: Số tiền gửi mỗi tháng
    i: Lãi suất tháng
    n: Số tháng

    Nếu gửi đầu tháng, nhân thêm (1+i).
    """

    validate_inputs(monthly_deposit, annual_rate, months)

    monthly_rate = annual_rate / 12

    if monthly_rate == 0:
        future_value = monthly_deposit * months

    else:
        future_value = monthly_deposit * (
            (1 + monthly_rate) ** months - 1
        ) / monthly_rate

    if deposit_at_beginning:
        future_value *= (1 + monthly_rate)

    total_deposits = monthly_deposit * months
    interest = future_value - total_deposits

    return {
        "monthly_deposit": monthly_deposit,
        "total_deposits": total_deposits,
        "interest": interest,
        "future_value": future_value,
        "rate": annual_rate,
        "months": months
    }


# =====================================================
# 5. SO SÁNH CÁC PHƯƠNG ÁN TIẾT KIỆM
# =====================================================

def compare_savings(
    principal,
    savings_options,
    years,
    compounds_per_year=12
):
    """
    So sánh nhiều ngân hàng hoặc phương án tiết kiệm.

    savings_options:
    [
        {"bank": "Bank A", "rate": 0.05},
        {"bank": "Bank B", "rate": 0.055}
    ]
    """

    results = []

    for option in savings_options:

        bank_name = option["bank"]
        rate = option["rate"]

        result = calculate_compound_interest(
            principal,
            rate,
            years,
            compounds_per_year
        )

        results.append({
            "bank": bank_name,
            "rate": rate * 100,
            "principal": principal,
            "interest": result["interest"],
            "future_value": result["future_value"]
        })

    return sorted(
        results,
        key=lambda x: x["future_value"],
        reverse=True
    )


# =====================================================
# 6. TÍNH TIẾN ĐỘ MỤC TIÊU TIẾT KIỆM
# =====================================================

def calculate_savings_goal(
    target_amount,
    current_amount,
    monthly_saving
):
    """
    Xác định số tháng cần thiết để đạt mục tiêu.
    """

    if target_amount <= 0:
        raise ValueError("Mục tiêu phải lớn hơn 0.")

    if current_amount < 0 or monthly_saving < 0:
        raise ValueError("Số tiền không được âm.")

    remaining = max(target_amount - current_amount, 0)

    if remaining == 0:
        months_needed = 0

    elif monthly_saving == 0:
        months_needed = None

    else:
        months_needed = math.ceil(
            remaining / monthly_saving
        )

    progress = min(
        current_amount / target_amount * 100,
        100
    )

    return {
        "target_amount": target_amount,
        "current_amount": current_amount,
        "remaining": remaining,
        "monthly_saving": monthly_saving,
        "months_needed": months_needed,
        "progress": progress
    }


# =====================================================
# 7. TÍNH SỐ TIỀN CẦN GỬI MỖI THÁNG
# =====================================================

def calculate_required_monthly_saving(
    target_amount,
    current_amount,
    months
):
    """
    Tính số tiền cần tiết kiệm mỗi tháng
    để đạt mục tiêu, chưa tính lãi.
    """

    if target_amount <= 0:
        raise ValueError("Mục tiêu phải lớn hơn 0.")

    if current_amount < 0:
        raise ValueError("Số tiền hiện tại không được âm.")

    if months <= 0:
        raise ValueError("Thời gian phải lớn hơn 0.")

    remaining = max(target_amount - current_amount, 0)

    monthly_saving = remaining / months

    return monthly_saving


# =====================================================
# 8. QUY ĐỔI LÃI SUẤT
# =====================================================

def percent_to_decimal(rate_percent):
    """
    Chuyển lãi suất phần trăm thành số thập phân.

    Ví dụ:
    5% -> 0.05
    """

    if rate_percent < 0:
        raise ValueError("Lãi suất không được âm.")

    return rate_percent / 100


def decimal_to_percent(rate_decimal):
    """
    Chuyển số thập phân thành phần trăm.
    """

    if rate_decimal < 0:
        raise ValueError("Lãi suất không được âm.")

    return rate_decimal * 100


# =====================================================
# 9. TÍNH LÃI SUẤT THỰC NHẬN HÀNG THÁNG
# =====================================================

def calculate_monthly_rate(annual_rate):
    """
    Chuyển lãi suất năm thành lãi suất tháng
    theo cách chia đều đơn giản.
    """

    if annual_rate < 0:
        raise ValueError("Lãi suất không được âm.")

    return annual_rate / 12
