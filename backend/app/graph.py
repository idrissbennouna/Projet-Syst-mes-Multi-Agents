from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from app.state import MedicalState
from app.nodes.supervisor import supervisor_node
from app.nodes.diagnostic_agent import diagnostic_agent_node
from app.nodes.physician_review import physician_review_node
from app.nodes.report_agent import report_agent_node


def build_graph():

    builder = StateGraph(MedicalState)

    builder.add_node("supervisor",       supervisor_node)
    builder.add_node("diagnostic_agent", diagnostic_agent_node)
    builder.add_node("physician_review", physician_review_node)
    builder.add_node("report_agent",     report_agent_node)

    builder.add_edge(START, "supervisor")

    builder.add_conditional_edges(
        "supervisor",
        lambda state: state.get("next", "diagnostic_agent"),
        {
            "diagnostic_agent": "diagnostic_agent",
            "physician_review": "physician_review",
            "report_agent":     "report_agent",
            "FINISH":           END,
        }
    )

    builder.add_edge("diagnostic_agent", "supervisor")
    builder.add_edge("physician_review", "report_agent")
    builder.add_edge("report_agent", END)

    return builder.compile(
        checkpointer=MemorySaver(),
        # ✅ CORRECTION CLÉE :
        # interrupt_after diagnostic_agent → le graphe s'arrête après chaque question
        # et attend la réponse du patient via /resume
        interrupt_after=["diagnostic_agent"],
        interrupt_before=["physician_review"],
    )


medical_graph = build_graph()