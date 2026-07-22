"""The graph's nodes and routers, plus the API clients they share."""

import os
from dotenv import load_dotenv

# Supadata API
from supadata import Supadata, SupadataError

# YouTube Data API v3
from googleapiclient.discovery import build

# LangChain
from langchain_core.messages import HumanMessage

from prompts import SUMMARIZER_SYSTEM,REPORT_SYSTEM
from llm import llm
from classes import structured_llm,OverallState,Transcript

load_dotenv()

# Initialize the clients
supadata = Supadata(api_key=os.environ["SUPADATA_API_KEY"])
youtube = build("youtube", "v3", developerKey=os.environ["YOUTUBE_API_KEY"])

def normalize_query(state: OverallState) -> dict:
    plan = structured_llm.invoke(
        f"The user asked: {state['raw_prompt']}\n"
        "Produce both a cleaned-up version of their question and a YouTube search query."
    )
    return {
        "corrected_prompt": plan.corrected_prompt,
        "search_query": plan.search_query,
    }

def search_results(state:OverallState):
    videos = state.get("videos")
    if videos :
        return "continue"
    return "no results"

def search_youtube(state: OverallState) -> dict:
    response = youtube.search().list(
        part="id,snippet", q=state["search_query"], type="video", maxResults=3
    ).execute()
    videos = [
        {
            "video_id": item["id"]["videoId"],
            "title": item["snippet"]["title"],
            "url": f"https://youtu.be/{item['id']['videoId']}",
        }
        for item in response["items"]
    ]
    if not videos:
        # This route ends the graph, so write the report here or it stays unset.
        return {"videos": [], "report": f"No videos found for \"{state['search_query']}\"."}
    return {"videos": videos}

def transcript_result(state:OverallState):
    transcripts = state.get("transcripts")
    if transcripts:
        return "continue"
    return "no transcripts"

def fetch_transcripts(state: OverallState) -> dict:
    transcripts: list[Transcript] = []
    for video in state["videos"]:
        base = {"video_id": video["video_id"], "title": video["title"], "url": video["url"]}
        try:
            result = supadata.transcript(url=video["url"], lang="en", text=True, mode="auto")
        except SupadataError as e:
            status = "no_transcript" if "transcript" in e.error else "error"
            transcripts.append({**base, "text": "", "lang": "", "status": status})
            continue
        except Exception:
            # Timeouts, auth failures, rate limits: one bad video shouldn't
            # discard the transcripts already fetched.
            transcripts.append({**base, "text": "", "lang": "", "status": "error"})
            continue
        transcripts.append({**base, "text": result.content, "lang": result.lang, "status": "ok"})

    if not transcripts:
        # This route ends the graph, so write the report here or it stays unset.
        return {"transcripts": [], "report": "No transcripts could be fetched."}
    return {"transcripts": transcripts}

def send(state:OverallState)->OverallState:
    """Passthrough. Exists only as the single point the workers fan out from."""
    return state

def summarize_at(state: OverallState, index: int) -> dict:
    transcripts = state["transcripts"]
    # maxResults=3 is a ceiling, not a promise: narrow queries return fewer.
    if index >= len(transcripts):
        return {"summaries": []}

    transcript = transcripts[index]
    base = {
        "video_id": transcript["video_id"],
        "title": transcript["title"],
        "url": transcript["url"],
    }

    if transcript["status"] != "ok":
        return {"summaries": [{**base, "summary": "", "status": "skipped"}]}

    response = llm.invoke([
        SUMMARIZER_SYSTEM,
        HumanMessage(
            f"The user's question: {state['corrected_prompt']}\n\n"
            f"Transcript of \"{transcript['title']}\":\n{transcript['text']}"
        ),
    ])
    # .text flattens Gemini's content blocks; .content would be a list of dicts.
    return {"summaries": [{**base, "summary": response.text, "status": "ok"}]}

def video1(state: OverallState) -> dict:
    return summarize_at(state, 0)

def video2(state: OverallState) -> dict:
    return summarize_at(state, 1)

def video3(state: OverallState) -> dict:
    return summarize_at(state, 2)

def reducer(state: OverallState) -> dict:
    usable = [s for s in state["summaries"] if s["status"] == "ok"]
    if not usable:
        return {"report": "None of the videos found had a usable transcript."}

    blocks = "\n\n".join(
        f'SOURCE: "{s["title"]}"\nURL: {s["url"]}\n{s["summary"]}' for s in usable
    )
    unavailable = [s["title"] for s in state["summaries"] if s["status"] != "ok"]
    if unavailable:
        blocks += "\n\nUnavailable (no usable transcript): " + ", ".join(unavailable)

    response = llm.invoke([
        REPORT_SYSTEM,
        HumanMessage(f"The user's question: {state['corrected_prompt']}\n\n{blocks}"),
    ])
    return {"report": response.text}