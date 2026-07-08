"""
graph.py
─────────
Wires the four agents into a LangGraph StateGraph using the Supervisor
orchestration pattern: a central `supervisor_route` conditional edge
decides which worker runs next, based purely on what's already in
`completed_agents`. Workers never call each other directly — they only
report back to the supervisor. This keeps the system easy to extend:
adding a 4th worker agent (e.g. an ESG Agent) means adding one node and
one line in `supervisor_route`, with zero changes to existing agents.

    entry
      │
      ▼
  ┌─────────────┐
  │ supervisor  │◄────────────────────┐
  │  (router)   │                     │
  └──────┬──────┘                     │
         │  routes by completed_agents│
    ┌────┼────────┬───────────┐       │
    ▼    ▼         ▼          ▼       │
research valuation  risk   synthesize │
    │        │        │         │     │
    └────────┴────────┴─────────┘─────┘
                                 │
                                 ▼
                                END
"""
from __future__ import annotations
from langgraph.graph import StateGraph, END

from state import AgentState
from agents.research_agent import research_node
from agents.valuation_agent import valuation_node
from agents.risk_agent import risk_node
from agents.supervisor import supervisor_route, synthesize_node


def build_graph():
    graph = StateGraph(AgentState)

    # Worker nodes
    graph.add_node("research", research_node)
    graph.add_node("valuation", valuation_node)
    graph.add_node("risk", risk_node)
    graph.add_node("synthesize", synthesize_node)

    # A no-op "supervisor" node so the router has somewhere to sit between
    # workers; all it does is pass state through. The real decision-making
    # is in the `supervisor_route` conditional-edge function.
    graph.add_node("supervisor", lambda state: {})

    graph.set_entry_point("supervisor")

    graph.add_conditional_edges(
        "supervisor",
        supervisor_route,
        {
            "research": "research",
            "valuation": "valuation",
            "risk": "risk",
            "synthesize": "synthesize",
        },
    )
    # Every worker reports back to the supervisor for the next routing decision.
    graph.add_edge("research", "supervisor")
    graph.add_edge("valuation", "supervisor")
    graph.add_edge("risk", "supervisor")
    graph.add_edge("synthesize", END)

    return graph.compile()


def run_research(company_query: str, verbose: bool = True) -> AgentState:
    app = build_graph()
    init_state: AgentState = {
        "company_query": company_query,
        "completed_agents": [],
        "messages": [],
        "next_agent": "research",
    }
    final_state = app.invoke(init_state)
    if verbose:
        print("\n--- Orchestration trace ---")
        for m in final_state["messages"]:
            print("  " + m)
    return final_state


if __name__ == "__main__":
    import sys
    query = sys.argv[1] if len(sys.argv) > 1 else "Infosys"
    result = run_research(query)
    print("\n" + result["final_report"])
