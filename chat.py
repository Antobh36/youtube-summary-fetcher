"""Plain conversational chat with Gemini. No YouTube, no graph.

Unlike run.py this keeps history, so follow-up questions work.
"""

import os
import sys

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

load_dotenv()

SYSTEM = SystemMessage("You are a helpful assistant. Answer plainly and concisely.")

EXIT_WORDS = {"exit", "quit", "q", ":q"}
RESET_WORDS = {"reset", "clear", "/reset", "/clear"}


def main() -> int:
    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        print("Missing from .env: GOOGLE_API_KEY")
        return 1

    # API keys travel in HTTP headers, which must be ASCII. A key pasted with
    # curly quotes fails deep in the client as a confusing UnicodeEncodeError.
    if not api_key.isascii():
        print("GOOGLE_API_KEY contains a non-ASCII character - check for curly quotes around the value in .env.")
        return 1
    if api_key[0] in "\"'" or api_key[-1] in "\"'":
        print("GOOGLE_API_KEY still has quotes around it - remove them in .env.")
        return 1

    # Imported after the env check so a missing key gives the message above.
    from llm import llm

    print('Chatting with Gemini 2.5 Flash. "reset" clears history, "exit" quits.')
    history: list[HumanMessage | AIMessage] = []

    while True:
        try:
            prompt = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0

        if not prompt:
            continue
        if prompt.lower() in EXIT_WORDS:
            return 0
        if prompt.lower() in RESET_WORDS:
            history.clear()
            print("  (history cleared)")
            continue

        history.append(HumanMessage(prompt))
        print()

        # Stream tokens so long answers appear as they are generated.
        reply = ""
        try:
            for chunk in llm.stream([SYSTEM, *history]):
                # .text flattens Gemini's content blocks into a plain string.
                print(chunk.text, end="", flush=True)
                reply += chunk.text
            print()
        except KeyboardInterrupt:
            print("\n  (cancelled)")
            history.pop()
            continue
        except Exception as e:
            print(f"  Something went wrong: {type(e).__name__}: {e}")
            history.pop()
            continue

        history.append(AIMessage(reply))


if __name__ == "__main__":
    sys.exit(main())
