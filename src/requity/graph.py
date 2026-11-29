from datetime import datetime, timezone
from typing import TypedDict

from langgraph.graph import START, END, StateGraph
from langgraph.graph.state import CompiledStateGraph

from requity.contracts import ResearchReport, ResearchRequest


# state contract
class ResearchInput(TypedDict):
    request: ResearchRequest


class ResearchOutput(TypedDict):
    report: ResearchReport


class ResearchState(ResearchInput, ResearchOutput):
    pass


# node
def draft_report(state: ResearchState) -> ResearchOutput:
    request = state["request"]

    report = ResearchReport(
        ticker=request.ticker,
        generated_at=datetime.now(timezone.utc),
        summary="Research workflow has not yet been connected to data sources.",
        claims=[],
        metrics=[],
        warnings=["Placeholder report; no external research has run."],
    )

    return {"report": report}


# graph builder
def build_graph() -> CompiledStateGraph[
    ResearchState,  # state type
    None,  # context typ (no context defined yet)
    ResearchInput,  # the graph's input type
    ResearchOutput,  # output type
]:
    builder = StateGraph(ResearchState, input_schema=ResearchInput, output_schema=ResearchOutput)

    builder.add_node("draft_report", draft_report)
    builder.add_edge(START, "draft_report")
    builder.add_edge("draft_report", END)

    return builder.compile()


research_graph = build_graph()


def run_research(request: ResearchRequest) -> ResearchReport:
    graph_input: ResearchInput = {"request": request}

    result = research_graph.invoke(graph_input)

    return ResearchReport.model_validate(result["report"])
