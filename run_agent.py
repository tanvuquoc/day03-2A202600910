import os
from dotenv import load_dotenv

from src.core.openai_provider import OpenAIProvider
from src.agent.agent import ReActAgent

load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")
model = os.getenv("DEFAULT_MODEL", "openai/gpt-4o-mini")

if not api_key:
    raise ValueError("Missing OPENAI_API_KEY in .env")

TOOLS = [
    {
        "name": "calculate_dti",
        "description": (
            "Calculate debt-to-income ratio. "
            "Use when monthly_income and monthly_debt are available. "
            "Args JSON: monthly_income:number, monthly_debt:number."
        ),
    },
    {
        "name": "check_policy",
        "description": (
            "Check basic loan eligibility policy. "
            "Use when age, employment_months, and loan_amount are available. "
            "Args JSON: age:int, employment_months:int, loan_amount:number."
        ),
    },
    {
        "name": "calculate_credit_utilization",
        "description": (
            "Calculate credit utilization ratio. "
            "Use when current_credit_used and credit_limit are available. "
            "Args JSON: current_credit_used:number, credit_limit:number."
        ),
    },
    {
        "name": "analyze_transaction_behavior",
        "description": (
            "Analyze transaction behavior using average transaction count in the latest 1 month, "
            "average transaction count over 12 months, and average transaction volume over 4 months. "
            "Args JSON: avg_transactions_1m:number, avg_transactions_12m:number, avg_volume_4m:number."
        ),
    },
    {
        "name": "compare_interest_rates",
        "description": (
            "Compare bank interest rate with market interest rate. "
            "Use when bank_interest_rate and market_interest_rate are available. "
            "Args JSON: bank_interest_rate:number, market_interest_rate:number. "
            "Example: 10.5% should be passed as 0.105."
        ),
    },
    {
        "name": "make_preliminary_loan_recommendation",
        "description": (
            "Combine risk signals into a preliminary loan recommendation. "
            "Use after DTI, credit utilization, transaction behavior, policy, and interest rate checks are completed. "
            "Args JSON: dti_risk:str, utilization_risk:str, activity_flag:str, volume_flag:str, policy_eligible:bool, rate_flag:str."
        ),
    },
    {
        "name": "recommend_next_questions",
        "description": (
            "Recommend follow-up questions when required fields are missing. "
            "Args JSON: missing_fields:list."
        ),
    },
]

llm = OpenAIProvider(model_name=model, api_key=api_key)
agent = ReActAgent(llm=llm, tools=TOOLS, max_steps=8)

if __name__ == "__main__":
    query = input("User: ")
    answer = agent.run(query)
    print("\nAgent:", answer)