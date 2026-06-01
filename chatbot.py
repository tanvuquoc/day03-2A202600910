import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

api_key=os.getenv("OPENAI_API_KEY")
base_url=os.getenv("OPENAI_BASE_URL")
model=os.getenv("DEFAULT_MODEL", "openai/gpt-4o-mini")

if not api_key:
    raise ValueError("Missing OPENAI_API_KEY in .env")

client = OpenAI(api_key=api_key, base_url=base_url)

SYSTEM_PROMPT = """
Bạn là chatbot hỗ trợ tiếp nhận hồ sơ vay.
Bạn chỉ trả lời dựa trên thông tin người dùng cung cấp.
Không được bịa số liệu như thu nhập, khoản nợ, điểm tín dụng, hay kết quả phê duyệt.
Nếu thiếu thông tin, hãy nói rõ cần bổ sung thông tin nào.
Trả lời bằng tiếng Việt, ngắn gọn, dễ hiểu.
"""

def chat(user_query: str) -> str:
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_query}
        ]
    )
    return response.choices[0].message.content

if __name__ == "__main__":
    query = input("User: ")
    answer = chat(query)
    print("\nChatbot:", answer)