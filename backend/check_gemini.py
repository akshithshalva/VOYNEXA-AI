import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise RuntimeError("GEMINI_API_KEY is missing")

client = genai.Client(api_key=api_key)

model = "gemini-3.5-flash-lite"

try:
    response = client.models.generate_content(
        model=model,
        contents="Say hello in one sentence."
    )

    print("Gemini generation successful!")
    print("Model:", model)
    print("Response:", response.text)

except Exception as error:
    print("Gemini generation failed:")
    print(type(error).__name__, str(error))