from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_openai import ChatOpenAI

from app.state import MedicalState
from app.tools.patient_tools import CLINICAL_QUESTIONS
from app.tools.care_tools import recommend_interim_care, detect_red_flags


def diagnostic_agent_node(state: MedicalState) -> MedicalState:

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.3)

    patient_info = state.get("patient_info", "")
    messages     = state.get("messages", [])

    # Reconstruire les réponses patient depuis les messages
    human_answers = [
        msg.content
        for msg in messages
        if isinstance(msg, HumanMessage)
        and msg.content.strip() != patient_info.strip()
    ]

    patient_qa = [
        {"question": CLINICAL_QUESTIONS[i], "answer": answer}
        for i, answer in enumerate(human_answers)
        if i < len(CLINICAL_QUESTIONS)
    ]

    question_count = len(patient_qa)

    # ── Phase 1 : poser la prochaine question ────────────────────────────
    if question_count < 5:
        next_question = CLINICAL_QUESTIONS[question_count]

        # Le graphe va s'interrompre ICI grâce à interrupt_after=["diagnostic_agent"]
        # et attendre la réponse patient via POST /consultation/resume
        return {
            "messages":       [AIMessage(content=f"Question {question_count + 1}/5 : {next_question}")],
            "question_count": question_count,
            "patient_qa":     patient_qa,
            "next":           "diagnostic_agent",  # supervisor reviendra ici tant que < 5
        }

    # ── Phase 2 : produire la synthèse après 5 réponses ──────────────────
    qa_context = "\n".join(
        f"Q{i+1}: {qa['question']}\nR: {qa['answer']}"
        for i, qa in enumerate(patient_qa)
    )

    response = llm.invoke([
        SystemMessage(content="Tu es un assistant d'orientation clinique préliminaire. Tu ne poses jamais de diagnostic définitif."),
        HumanMessage(content=f"""
Motif : {patient_info}

Questions/Réponses :
{qa_context}

Produis :
1. Une SYNTHÈSE CLINIQUE PRÉLIMINAIRE structurée
2. Une RECOMMANDATION INTERMÉDIAIRE prudente

Format :
---SYNTHÈSE---
[ta synthèse]
---FIN SYNTHÈSE---

---RECOMMANDATION---
[ta recommandation]
---FIN RECOMMANDATION---

Ne pose pas de diagnostic définitif.
"""),
    ])

    full_text = response.content
    diagnostic_summary = _extract_block(full_text, "---SYNTHÈSE---", "---FIN SYNTHÈSE---") or full_text
    interim_raw        = _extract_block(full_text, "---RECOMMANDATION---", "---FIN RECOMMANDATION---")

    all_symptoms = " ".join([patient_info] + [qa["answer"] for qa in patient_qa])

    try:
        red_flags_result = detect_red_flags.invoke({"symptoms_description": all_symptoms})
        has_red_flags    = red_flags_result.get("has_red_flags", False) if isinstance(red_flags_result, dict) else False
    except Exception:
        has_red_flags = False

    try:
        interim_care = recommend_interim_care.invoke({
            "symptoms_severity": "sévère" if has_red_flags else "modéré",
            "has_fever":         "fièvre" in all_symptoms.lower(),
            "has_red_flags":     has_red_flags,
        })
    except Exception:
        interim_care = interim_raw

    return {
        "messages": [AIMessage(content=(
            f"✅ Synthèse clinique préliminaire :\n\n{diagnostic_summary}\n\n"
            f"📋 Recommandation intermédiaire :\n{interim_care}\n\n"
            f"📨 Dossier transmis au médecin traitant pour validation."
        ))],
        "question_count":     5,
        "patient_qa":         patient_qa,
        "diagnostic_summary": diagnostic_summary,
        "interim_care":       str(interim_care),
        "next":               "supervisor",  # supervisor voit question_count=5 → physician_review
    }


def _extract_block(text: str, start_tag: str, end_tag: str) -> str:
    if start_tag in text and end_tag in text:
        start = text.find(start_tag) + len(start_tag)
        end   = text.find(end_tag)
        return text[start:end].strip()
    return ""