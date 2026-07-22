# YouTube Summary Fetcher

Ask a question, get an answer researched from YouTube. A LangGraph pipeline
searches YouTube, pulls transcripts, summarizes the top three videos in
parallel, and synthesizes one report with per-source attribution.

```
> what is fastapi?
  ... cleaning up the question
  ... search query: what is fastapi python framework
  ... searching YouTube
      - FastAPI explained in 2 minutes
      - Python FastAPI Tutorial: Build a REST API in 15 Minutes
      - #1 FastAPI - Python Web Framework
  ... fetching transcripts
  ... summarized: FastAPI explained in 2 minutes
  ...
  ... writing the report

ANSWER: FastAPI is a high-performance, modern web framework for Python ...
```

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env          # then fill in your keys
```

You need three keys:

| Variable | Where to get it |
| --- | --- |
| `GOOGLE_API_KEY` | [AI Studio](https://aistudio.google.com/apikey) |
| `YOUTUBE_API_KEY` | [Cloud Console](https://console.cloud.google.com/apis/credentials) - enable **YouTube Data API v3** first |
| `SUPADATA_API_KEY` | [supadata.ai](https://supadata.ai) |

Paste them bare, with no quotes. Curly quotes from a copy-paste will fail as a
`UnicodeEncodeError`, since API keys travel in ASCII-only HTTP headers.

`GEMINI_MODEL` is optional; run `python list_models.py` to see what your key can
call.

## Usage

```bash
python run.py     # research pipeline - question in, report out
python chat.py    # plain Gemini chat, keeps conversation history
```

## How it works

```
START -> normalizer -> search -> transcriber -> send -> video1 ---> reporter -> END
                         |            |                 video2 -/
                         |            |                 video3 -/
                      (no results)  (no transcripts)
                         |            |
                        END          END
```

| File | Role |
| --- | --- |
| `graph.py` | Wires the nodes together and compiles the graph |
| `nodes.py` | Node and router functions, plus the shared API clients |
| `classes.py` | `OverallState` and the TypedDicts flowing through it |
| `prompts.py` | System prompts for the summarizers and report writer |
| `llm.py` | The shared Gemini client |
| `run.py` / `chat.py` | Entry points |

`summaries` uses an `operator.add` reducer so `video1`/`video2`/`video3` can
write to the same state key in parallel without overwriting each other.

## Costs and limits

One question costs five Gemini calls, one YouTube search, and up to three
transcript fetches. The YouTube free tier is 10,000 units/day and a search costs
100 units, so roughly 100 questions per day.

## Known limitations

- Fixed at three videos. Adding a fourth means adding a `video4` node and edge.
- Videos with no transcript are reported as unavailable rather than replaced.
- No caching; asking the same question twice does all the work twice.
