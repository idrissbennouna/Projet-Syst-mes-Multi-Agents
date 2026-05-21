"""
Tools pour la recommandation intermédiaire de soins.
Utilisés par le DiagnosticAgent pour générer des recommandations prudentes.
"""
from langchain_core.tools import tool
from typing import Optional


@tool
def recommend_interim_care(
    symptoms_severity: str,
    has_fever: bool = False,
    has_red_flags: bool = False,
    chronic_conditions: Optional[str] = None
) -> str:
    """
    Génère une recommandation intermédiaire de soins générale et prudente,
    basée sur les symptômes rapportés. Ne remplace pas l'avis médical.

    Args:
        symptoms_severity: Niveau de sévérité perçu ("léger", "modéré", "sévère")
        has_fever: Le patient a-t-il de la fièvre ?
        has_red_flags: Y a-t-il des signes d'alarme (red flags) ?
        chronic_conditions: Antécédents chroniques éventuels

    Returns:
        Recommandation intermédiaire structurée
    """
    recommendations = []
    urgency = "faible"

    # Mesures générales toujours recommandées
    recommendations.append("✅ Repos suffisant (au moins 8h de sommeil)")
    recommendations.append("✅ Hydratation adéquate (1,5 à 2L d'eau par jour)")
    recommendations.append("✅ Surveillance de l'évolution des symptômes")

    if has_fever:
        recommendations.append("🌡️ Surveiller la température toutes les 4h")
        recommendations.append("🌡️ Antipyrétiques si T° > 38,5°C (paracétamol selon prescription)")
        urgency = "modérée"

    if symptoms_severity in ["modéré", "sévère"]:
        recommendations.append("📋 Prendre note de l'évolution des symptômes pour la consultation")
        urgency = "modérée"

    if has_red_flags:
        recommendations.append("🚨 CONSULTATION URGENTE RECOMMANDÉE")
        recommendations.append("🚨 En cas d'aggravation rapide, appeler le 15 (SAMU)")
        urgency = "élevée"
    else:
        recommendations.append("📅 Consultation médicale dans les 24-48h si pas d'amélioration")

    if chronic_conditions:
        recommendations.append(f"⚠️ Tenir compte des antécédents : {chronic_conditions}")

    disclaimer = (
        "\n⚠️ IMPORTANT : Ces recommandations sont préliminaires et indicatives. "
        "Elles ne remplacent pas une consultation médicale professionnelle. "
        "Ce système ne pose pas de diagnostic définitif."
    )

    result = f"RECOMMANDATION INTERMÉDIAIRE (Urgence : {urgency.upper()})\n"
    result += "─" * 50 + "\n"
    result += "\n".join(recommendations)
    result += disclaimer

    return result


@tool
def detect_red_flags(symptoms_description: str) -> dict:
    """
    Analyse la description des symptômes pour détecter des signes d'alarme (red flags).
    
    Args:
        symptoms_description: Description textuelle des symptômes du patient
    
    Returns:
        Dict avec has_red_flags (bool) et detected_flags (list)
    """
    red_flag_keywords = [
        "douleur thoracique", "chest pain", "oppression thoracique",
        "difficultés à respirer", "essoufflement sévère", "dyspnée",
        "perte de conscience", "syncope", "convulsion",
        "paralysie", "hémiplégie", "trouble de la parole",
        "sang dans les selles", "hémoptysie", "sang dans les urines",
        "douleur abdominale sévère", "ventre de bois",
        "méningisme", "raideur de la nuque",
        "confusion", "désorientation sévère"
    ]

    symptoms_lower = symptoms_description.lower()
    detected = [flag for flag in red_flag_keywords if flag in symptoms_lower]

    return {
        "has_red_flags": len(detected) > 0,
        "detected_flags": detected,
        "severity": "élevée" if detected else "à évaluer"
    }
