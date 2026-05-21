from langchain_core.messages import AIMessage

from app.state import MedicalState


def physician_review_node(state: MedicalState) -> MedicalState:

    physician_treatment = state.get("physician_treatment")

    if physician_treatment:

        return {
            "messages": [
                AIMessage(
                    content=(
                        f"Traitement médecin reçu :\n\n"
                        f"{physician_treatment}"
                    )
                )
            ],
            "next": "report_agent"
        }

    return {
        "messages": [
            AIMessage(
                content=(
                    "En attente du traitement du médecin."
                )
            )
        ],
        "waiting_for_input": True,
        "next": "FINISH"
    }