from app.state import MedicalState


def supervisor_node(state: MedicalState) -> MedicalState:

    final_report        = state.get("final_report")
    physician_treatment = state.get("physician_treatment")
    diagnostic_summary  = state.get("diagnostic_summary")
    question_count      = state.get("question_count", 0)

    if final_report:
        return {"next": "FINISH"}

    if physician_treatment:
        return {"next": "report_agent"}

    if diagnostic_summary and question_count >= 5:
        return {"next": "physician_review"}

    return {"next": "diagnostic_agent"}