"""Interactive front end: ask a question, get a report researched from YouTube.

Each question is an independent run. There is no memory between turns - use
chat.py for a conversation.
"""

import os
import sys

from dotenv import load_dotenv

load_dotenv()

REQUIRED_KEYS = ["GOOGLE_API_KEY", "YOUTUBE_API_KEY", "SUPADATA_API_KEY"]

# Printed as each node finishes. Nodes not listed here stay silent.
PROGRESS = {
    "normalizer": "cleaning up the question",
    "search": "searching YouTube",
    "transcriber": "fetching transcripts",
    "reporter": "writing the report",
}

EXIT_WORDS = {"exit", "quit", "q", ":q"}


def ask(app, question: str) -> None:
    """Run one question through the graph, printing progress as nodes finish."""
    report = None

    for chunk in app.stream({"raw_prompt": question}, stream_mode="updates"):
        for node, update in chunk.items():
            if node in PROGRESS:
                print(f"  ... {PROGRESS[node]}")

            if node == "normalizer":
                print(f"  ... search query: {update['search_query']}")
            elif node == "search":
                for video in update.get("videos", []):
                    print(f"      - {video['title']}")
            elif node.startswith("video"):
                # A worker returns no summary when the search came back with
                # fewer videos than there are worker nodes.
                for summary in update.get("summaries") or []:
                    verb = "summarized" if summary["status"] == "ok" else "skipped"
                    print(f"  ... {verb}: {summary['title']}")

            # search and transcriber can also end the run early with a report.
            if isinstance(update, dict) and update.get("report"):
                report = update["report"]

    print()
    print(report or "No report was produced.")


def main() -> int:
    missing = [key for key in REQUIRED_KEYS if not os.environ.get(key)]
    if missing:
        print("Missing from .env: " + ", ".join(missing))
        return 1

    # API keys travel in HTTP headers, which must be ASCII. A key pasted with
    # curly quotes fails deep in the client as a confusing UnicodeEncodeError.
    for key in REQUIRED_KEYS:
        value = os.environ[key]
        if not value.isascii():
            print(f"{key} contains a non-ASCII character - check for curly quotes around the value in .env.")
            return 1
        if value[0] in "\"'" or value[-1] in "\"'":
            print(f"{key} still has quotes around it - remove them in .env.")
            return 1

    # Imported after the env check so a missing key gives the message above
    # instead of a KeyError from nodes.py.
    from graph import app

    print('Ask a question and I will research it on YouTube. "exit" to quit.')

    while True:
        try:
            question = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0

        if not question:
            continue
        if question.lower() in EXIT_WORDS:
            return 0

        try:
            ask(app, question)
        except KeyboardInterrupt:
            print("\n  (cancelled)")
        except Exception as e:
            # Quota errors, network failures: report and keep the session alive.
            print(f"\n  Something went wrong: {type(e).__name__}: {e}")


if __name__ == "__main__":
    sys.exit(main())
