from datetime import datetime
from langchain_core.messages import AIMessage, SystemMessage, HumanMessage
from langchain_openai import ChatOpenAI

from app.state import MedicalState


def report_agent_node(state: MedicalState) -> MedicalState:
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.2)

    patient_info = state.get("patient_info", "")
    diagnostic_summary = state.get("diagnostic_summary", "")
    interim_care = state.get("interim_care", "")
    physician_treatment = state.get("physician_treatment", "")
    patient_qa = state.get("patient_qa", [])

    qa_text = "\n".join([
        f"Q{i+1}: {qa['question']}\nR: {qa['answer']}"
        for i, qa in enumerate(patient_qa)
    ])

    prompt = f"""
Patient: {patient_info}

Synthèse: {diagnostic_summary}

Recommandation: {interim_care}

Traitement médecin: {physician_treatment}

Q&A:
{qa_text}

Génère un rapport médical structuré.
"""

    response = llm.invoke([
        SystemMessage(content="Tu rédiges un rapport médical."),
        HumanMessage(content=prompt)
    ])

    final_report = f"""
RAPPORT FINAL
Date: {datetime.now()}

{response.content}

⚠️ Ceci n'est pas un diagnostic médical.
"""

    return {
        "messages": [AIMessage(content=final_report)],
        "final_report": final_report,
        "next": "FINISH"
    }