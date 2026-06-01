def calculate_dti(monthly_income: float, monthly_debt: float) -> dict:
    """
    Calculate Debt-to-Income ratio.
    """
    if monthly_income <= 0:
        return {"error": "monthly_income must be greater than 0"}

    dti_ratio = monthly_debt / monthly_income

    if dti_ratio < 0.35:
        risk_flag = "LOW"
    elif dti_ratio <= 0.5:
        risk_flag = "MEDIUM"
    else:
        risk_flag = "HIGH"

    return {
        "monthly_income": monthly_income,
        "monthly_debt": monthly_debt,
        "dti_ratio": round(dti_ratio, 2),
        "risk_flag": risk_flag
    }


def check_policy(age: int, employment_months: int, loan_amount: float) -> dict:
    """
    Check simple loan eligibility policy.
    """
    reasons = []

    if age < 18:
        reasons.append("Applicant is under 18.")

    if employment_months < 6:
        reasons.append("Employment history is shorter than 6 months.")

    if loan_amount > 500_000_000:
        reasons.append("Loan amount exceeds simple policy threshold of 500,000,000 VND.")

    return {
        "eligible": len(reasons) == 0,
        "reasons": reasons if reasons else ["Passed basic policy checks."]
    }


def recommend_next_questions(missing_fields: list) -> dict:
    """
    Recommend follow-up questions when required information is missing.
    """
    question_map = {
        "age": "Khách hàng bao nhiêu tuổi?",
        "income": "Thu nhập hàng tháng của khách hàng là bao nhiêu?",
        "debt": "Khách hàng đang trả nợ hàng tháng bao nhiêu?",
        "employment_months": "Khách hàng đã làm ở công việc hiện tại bao nhiêu tháng?",
        "loan_amount": "Khách hàng muốn vay bao nhiêu?"
    }

    questions = [
        question_map.get(field, f"Vui lòng bổ sung thông tin: {field}")
        for field in missing_fields
    ]

    return {"questions": questions}

def calculate_credit_utilization(current_credit_used: float, credit_limit: float) -> dict:
    """
    Calculate credit utilization ratio.
    """
    if credit_limit <= 0:
        return {"error": "credit_limit must be greater than 0"}

    utilization = current_credit_used / credit_limit

    if utilization < 0.3:
        risk_flag = "LOW"
    elif utilization <= 0.7:
        risk_flag = "MEDIUM"
    else:
        risk_flag = "HIGH"

    return {
        "current_credit_used": current_credit_used,
        "credit_limit": credit_limit,
        "utilization_ratio": round(utilization, 2),
        "risk_flag": risk_flag
    }


def analyze_transaction_behavior(
    avg_transactions_1m: float,
    avg_transactions_12m: float,
    avg_volume_4m: float
) -> dict:
    """
    Analyze recent transaction behavior compared with long-term average.
    """
    if avg_transactions_12m <= 0:
        return {"error": "avg_transactions_12m must be greater than 0"}

    transaction_change_ratio = avg_transactions_1m / avg_transactions_12m

    if transaction_change_ratio < 0.5:
        activity_flag = "DROP_SHARPLY"
    elif transaction_change_ratio > 1.5:
        activity_flag = "INCREASE_SHARPLY"
    else:
        activity_flag = "STABLE"

    if avg_volume_4m < 10_000_000:
        volume_flag = "LOW_VOLUME"
    elif avg_volume_4m <= 100_000_000:
        volume_flag = "NORMAL_VOLUME"
    else:
        volume_flag = "HIGH_VOLUME"

    return {
        "avg_transactions_1m": avg_transactions_1m,
        "avg_transactions_12m": avg_transactions_12m,
        "transaction_change_ratio": round(transaction_change_ratio, 2),
        "activity_flag": activity_flag,
        "avg_volume_4m": avg_volume_4m,
        "volume_flag": volume_flag
    }


def compare_interest_rates(bank_interest_rate: float, market_interest_rate: float) -> dict:
    """
    Compare bank loan interest rate with market interest rate.
    """
    spread = bank_interest_rate - market_interest_rate

    if spread < -0.01:
        rate_flag = "BANK_RATE_BELOW_MARKET"
    elif spread <= 0.01:
        rate_flag = "BANK_RATE_NEAR_MARKET"
    else:
        rate_flag = "BANK_RATE_ABOVE_MARKET"

    return {
        "bank_interest_rate": bank_interest_rate,
        "market_interest_rate": market_interest_rate,
        "spread": round(spread, 4),
        "rate_flag": rate_flag
    }


def make_preliminary_loan_recommendation(
    dti_risk: str,
    utilization_risk: str,
    activity_flag: str,
    volume_flag: str,
    policy_eligible: bool,
    rate_flag: str
) -> dict:
    """
    Combine risk signals into a preliminary recommendation.
    This is not a final bank approval decision.
    """
    risk_points = 0
    reasons = []

    if not policy_eligible:
        risk_points += 3
        reasons.append("Basic policy check failed.")

    if dti_risk == "HIGH":
        risk_points += 3
        reasons.append("DTI risk is high.")
    elif dti_risk == "MEDIUM":
        risk_points += 1
        reasons.append("DTI risk is medium.")

    if utilization_risk == "HIGH":
        risk_points += 2
        reasons.append("Credit utilization is high.")
    elif utilization_risk == "MEDIUM":
        risk_points += 1
        reasons.append("Credit utilization is medium.")

    if activity_flag == "DROP_SHARPLY":
        risk_points += 2
        reasons.append("Recent transaction activity dropped sharply.")
    elif activity_flag == "INCREASE_SHARPLY":
        risk_points += 1
        reasons.append("Recent transaction activity increased sharply and may need review.")

    if volume_flag == "LOW_VOLUME":
        risk_points += 1
        reasons.append("Recent transaction volume is low.")

    if rate_flag == "BANK_RATE_ABOVE_MARKET":
        risk_points += 1
        reasons.append("Bank rate is above market rate, affordability should be reviewed.")

    if risk_points <= 2:
        recommendation = "LOW_RISK_PRELIMINARY"
    elif risk_points <= 5:
        recommendation = "MEDIUM_RISK_REVIEW_REQUIRED"
    else:
        recommendation = "HIGH_RISK_HUMAN_REVIEW_REQUIRED"

    return {
        "risk_points": risk_points,
        "recommendation": recommendation,
        "reasons": reasons if reasons else ["No major risk flags detected."],
        "note": "This is a preliminary assessment, not a final loan approval decision."
    }