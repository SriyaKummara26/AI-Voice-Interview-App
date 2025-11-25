import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# Test available models
models_to_test = [
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
    "mixtral-8x7b-32768",
    "gemma2-9b-it"
]

print("Testing Groq Models:\n")

for model in models_to_test:
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": "Say 'working'"}],
            max_tokens=10
        )
        print(f"✅ {model}: {response.choices[0].message.content}")
    except Exception as e:
        print(f"❌ {model}: {str(e)[:100]}")

print("\nRecommended: llama-3.3-70b-versatile")