from src.tools.credit_tools import (
    calculate_dti,
    check_policy,
    recommend_next_questions,
    calculate_credit_utilization,
    analyze_transaction_behavior,
    compare_interest_rates,
    make_preliminary_loan_recommendation,
)

print("Test calculate_dti:")
dti = calculate_dti(monthly_income=20_000_000, monthly_debt=8_000_000)
print(dti)

print("\nTest check_policy:")
policy = check_policy(age=25, employment_months=12, loan_amount=200_000_000)
print(policy)

print("\nTest calculate_credit_utilization:")
utilization = calculate_credit_utilization(
    current_credit_used=30_000_000,
    credit_limit=100_000_000
)
print(utilization)

print("\nTest analyze_transaction_behavior:")
txn = analyze_transaction_behavior(
    avg_transactions_1m=40,
    avg_transactions_12m=35,
    avg_volume_4m=80_000_000
)
print(txn)

print("\nTest compare_interest_rates:")
rate = compare_interest_rates(
    bank_interest_rate=0.105,
    market_interest_rate=0.095
)
print(rate)

print("\nTest make_preliminary_loan_recommendation:")
recommendation = make_preliminary_loan_recommendation(
    dti_risk=dti["risk_flag"],
    utilization_risk=utilization["risk_flag"],
    activity_flag=txn["activity_flag"],
    volume_flag=txn["volume_flag"],
    policy_eligible=policy["eligible"],
    rate_flag=rate["rate_flag"]
)
print(recommendation)

print("\nTest recommend_next_questions:")
print(recommend_next_questions(["age", "income", "debt", "credit_limit"]))