"""Graph state schema and the structured-output model used by the normalizer."""

import operator
from llm import llm
from pydantic import BaseModel, Field
from typing import TypedDict,Annotated

# Forces the model to return both fields as typed data instead of free text.
class QueryPlan(BaseModel):
    corrected_prompt: str = Field(description="The user's question with grammar and spelling fixed. Do not change meaning or add words.")
    search_query: str = Field(description="3-6 keywords formatted as a YouTube search. Strip filler and question words.")

structured_llm = llm.with_structured_output(QueryPlan)

class Video(TypedDict):
    video_id: str
    title: str
    url: str

class Transcript(TypedDict):
    video_id: str
    title: str          # carried from search so workers don't re-query
    url: str
    text: str           # Supadata's segments joined into one string
    lang: str
    status: str         # "ok" | "no_transcript" | "error"


class Summary(TypedDict):
    video_id: str
    title: str
    url: str
    summary: str        # the LLM's output
    status: str         # "ok" | "skipped" | "error"

class OverallState(TypedDict):
    raw_prompt: str            # what the user typed
    corrected_prompt: str      # grammar fixed, meaning unchanged
    search_query: str          # keywords for YouTube, not the same thing
    videos: list[Video]
    transcripts: list[Transcript]
    # operator.add concatenates instead of overwriting, so the three summarizer
    # nodes can write to this key in parallel without clobbering each other.
    summaries: Annotated[list[Summary], operator.add]
    report: str                # the final synthesized answer