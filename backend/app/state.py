"""
État partagé du graphe médical multi-agents.
"""
from typing import Annotated, Optional
from typing_extensions import TypedDict, Literal
from langgraph.graph.message import add_messages


class MedicalState(TypedDict, total=False):
    """
    État partagé entre tous les agents du workflow médical.
    """
    # Messages LangChain (conversation complète)
    messages: Annotated[list, add_messages]

    # Routing : indique quel nœud doit être exécuté ensuite
    next: Literal[
        "diagnostic_agent",
        "physician_review",
        "report_agent",
        "FINISH"
    ]

    # Informations patient initiales
    patient_info: str

    # Compteur de questions posées par le DiagnosticAgent (max 5)
    question_count: int

    
    waiting_for_input: bool

    # Réponses du patient (liste de dict {question, answer})
    patient_qa: list[dict]

    # Synthèse clinique préliminaire produite par le DiagnosticAgent
    diagnostic_summary: str

    # Recommandation intermédiaire de soins (avant le médecin)
    interim_care: str

    # Traitement ou conduite à tenir proposé par le médecin (Human-in-the-Loop)
    physician_treatment: str

    # Rapport final structuré produit par le ReportAgent
    final_report: str

    # ID de thread pour la persistance (LangGraph checkpointer)
    thread_id: Optional[str]
