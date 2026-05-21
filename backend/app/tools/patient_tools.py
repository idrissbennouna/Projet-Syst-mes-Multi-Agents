"""
Tools pour l'interaction avec le patient.
Utilisés par le DiagnosticAgent.
"""
from langchain_core.tools import tool


# Les 5 questions médicales standardisées
CLINICAL_QUESTIONS = [
    "Quel est votre symptôme principal et depuis combien de temps l'avez-vous ?",
    "Sur une échelle de 1 à 10, quelle est l'intensité de votre douleur ou gêne ?",
    "Avez-vous de la fièvre, des frissons ou des sueurs nocturnes ?",
    "Avez-vous des antécédents médicaux importants ou prenez-vous des médicaments ?",
    "Avez-vous d'autres symptômes associés (essoufflement, nausées, éruptions cutanées, etc.) ?",
]


@tool
def ask_patient(question_index: int) -> str:
    """
    Retourne la question à poser au patient selon l'index (0 à 4).
    Utilisé par le DiagnosticAgent pour poser les 5 questions successives.
    
    Args:
        question_index: Index de la question (0-4)
    
    Returns:
        La question à poser au patient
    """
    if 0 <= question_index < len(CLINICAL_QUESTIONS):
        return CLINICAL_QUESTIONS[question_index]
    return "Avez-vous quelque chose d'autre à signaler concernant votre état de santé ?"


@tool
def get_all_questions() -> list[str]:
    """
    Retourne la liste complète des 5 questions cliniques standardisées.
    
    Returns:
        Liste des 5 questions
    """
    return CLINICAL_QUESTIONS
