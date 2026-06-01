import os
from dotenv import load_dotenv
from src.core.openai_provider import OpenAIProvider

load_dotenv()

model = os.getenv("DEFAULT_MODEL", "openai/gpt-4o-mini")
api_key = os.getenv("OPENAI_API_KEY")

provider = OpenAIProvider(model_name=model, api_key=api_key)

result = provider.generate(
    prompt="Giải thích ReAct Agent là gì trong 3 câu tiếng Việt dễ hiểu.",
    system_prompt="Bạn là trợ lý AI, trả lời ngắn gọn, rõ ràng."
)

print(result["content"])
print("Usage:", result["usage"])
print("Latency:", result["latency_ms"], "ms")