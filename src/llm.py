import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.getenv("Z_AI_API_KEY"),
    base_url="https://api.z.ai/api/paas/v4/",
)


def evaluate_homework(prompt: str) -> str:
    completion = client.chat.completions.create(
        model="glm-4.7",
        messages=[{"role": "user", "content": prompt}],
    )
    return completion.choices[0].message.content
