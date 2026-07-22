import os

from dotenv import load_dotenv

# Gemini (via LangChain's Google GenAI integration)
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

# Run `python list_models.py` to see what your key can call, then set
# GEMINI_MODEL in .env to switch without touching code.
MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite")

llm = ChatGoogleGenerativeAI(model=MODEL)
