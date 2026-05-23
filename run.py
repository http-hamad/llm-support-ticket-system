# Entry point — loads environment variables and runs the full triage pipeline
import os
import sys

from dotenv import load_dotenv

load_dotenv()

api_key = os.environ.get("DEEPSEEK_API_KEY")
if not api_key:
    print("Error: DEEPSEEK_API_KEY is not set. Copy .env.example to .env and add your key.")
    sys.exit(1)

from src.application.pipeline_orchestrator import run

if __name__ == "__main__":
    run(api_key)
