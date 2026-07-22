"""Wires the nodes into the research pipeline and compiles it.

START -> normalizer -> search -> transcriber -> send -> video1/2/3 -> reporter
Both `search` and `transcriber` can bail out to END if they come up empty.
"""

# LangGraph
from langgraph.graph import StateGraph, START, END

from classes import OverallState
from nodes import (
    normalize_query,
    search_youtube,
    search_results,
    fetch_transcripts,
    transcript_result,
    send,
    video1,
    video2,
    video3,
    reducer,
)

graph = StateGraph(OverallState)

graph.add_node("normalizer", normalize_query)
graph.add_node("search", search_youtube)
graph.add_node("transcriber", fetch_transcripts)
graph.add_node("send", send)
graph.add_node("video1", video1)
graph.add_node("video2", video2)
graph.add_node("video3", video3)
graph.add_node("reporter", reducer)

graph.add_edge(START, "normalizer")
graph.add_edge("normalizer", "search")

# search_results and transcript_result are routers, not nodes: they return the
# string that picks the next edge. Adding them with add_node would hang the graph.
graph.add_conditional_edges(
    "search",
    search_results,
    {"continue": "transcriber", "no results": END},
)
graph.add_conditional_edges(
    "transcriber",
    transcript_result,
    {"continue": "send", "no transcripts": END},
)

# Three edges out of one node = the workers run in parallel; the operator.add
# reducer on `summaries` merges whatever they each return.
for worker in ("video1", "video2", "video3"):
    graph.add_edge("send", worker)
    graph.add_edge(worker, "reporter")

graph.add_edge("reporter", END)

app = graph.compile()


if __name__ == "__main__":
    result = app.invoke({"raw_prompt": "how does langgraph handle parallel nodes"})
    print(result["report"])