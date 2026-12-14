import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai

# Load the root AI-Security-Lab/.env file
ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

if not API_KEY:
    raise SystemExit("Error: GEMINI_API_KEY not found in .env")

client = genai.Client(api_key=API_KEY)

chat = client.chats.create(
    model=MODEL,
    config={
        "system_instruction": (
            "You are a helpful cybersecurity learning assistant. "
            "Explain concepts clearly and provide safe, educational examples."
        )
    },
)

print("=" * 50)
print("AI SECURITY LAB - GEMINI CHATBOT")
print(f"Model: {MODEL}")
print("Type /reset to clear conversation.")
print("Type /exit to quit.")
print("=" * 50)

while True:
    try:
        user_input = input("\nYou: ").strip()

        if not user_input:
            continue

        if user_input.lower() == "/exit":
            print("Chatbot: Goodbye!")
            break

        if user_input.lower() == "/reset":
            chat = client.chats.create(
                model=MODEL,
                config={
                    "system_instruction": (
                        "You are a helpful cybersecurity learning assistant. "
                        "Explain concepts clearly and provide safe, "
                        "educational examples."
                    )
                },
            )
            print("Chatbot: Conversation reset.")
            continue

        response = chat.send_message(user_input)
        print(f"\nGemini: {response.text}")

    except KeyboardInterrupt:
        print("\\nChatbot: Session ended.")
        break

    except Exception as error:
        error_name = type(error).__name__
        error_message = str(error).upper()

        if "503" in error_message or "UNAVAILABLE" in error_message:
            print("\\n[Service unavailable] Gemini is temporarily busy.")
            print("Wait and retry your prompt.")

        elif "429" in error_message:
            print("\\n[Rate limit] Check your API quota.")

        else:
            print(f"\\n[API Error] {error_name}: {error}")
