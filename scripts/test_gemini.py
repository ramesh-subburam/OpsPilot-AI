import os
import time

from dotenv import load_dotenv
from google import genai


def main():
    load_dotenv()

    api_key = os.getenv("GEMINI_API_KEY")
    model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

    if not api_key or "your_private" in api_key:
        raise RuntimeError("Check GEMINI_API_KEY in your .env file")

    print("Gemini API key loaded (hidden).", flush=True)
    print(f"Testing model: {model}", flush=True)
    print("Sending request...", flush=True)

    start = time.time()

    try:
        with genai.Client(api_key=api_key) as client:
            response = client.interactions.create(
                model=model,
                input="Reply with exactly: OpsPilot Gemini connection successful.",
                timeout=30,
                automatic_continuation=False,
            )

        print("\nSUCCESS!")
        print("Response:", response.output_text)
        print(f"Duration: {time.time() - start:.2f} seconds")

    except Exception as exc:
        print(f"\nFAILED: {type(exc).__name__}: {exc}")
        raise


if __name__ == "__main__":
    main()