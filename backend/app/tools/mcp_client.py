"""
Client MCP pour les agents LangGraph.
Permet aux agents d'appeler les outils du serveur MCP.
"""
import json
import subprocess
import asyncio
from typing import Optional
from langchain_core.tools import tool


class MCPClient:
    """
    Client simplifié pour communiquer avec le serveur MCP local.
    En production, utiliser le SDK MCP officiel avec connexion stdio/SSE.
    """
    
    def __init__(self, server_script: str = "mcp_server/server.py"):
        self.server_script = server_script
    
    async def call_tool(self, tool_name: str, arguments: dict) -> dict:
        """
        Appelle un outil du serveur MCP.
        
        Args:
            tool_name: Nom de l'outil à appeler
            arguments: Arguments de l'outil
        
        Returns:
            Résultat de l'outil
        """
        # En mode développement, appel direct aux fonctions
        # En production : utiliser mcp.client avec transport stdio
        from mcp_server.server import call_tool as server_call_tool
        from mcp import types
        
        result = await server_call_tool(tool_name, arguments)
        if result and isinstance(result, list):
            return json.loads(result[0].text)
        return {}


# Instance globale du client MCP
mcp_client = MCPClient()


# ─── Tools LangChain wrappant les outils MCP ─────────────────────────────────

@tool
def mcp_check_symptom_severity(symptom: str, intensity: int, additional_symptoms: list = None) -> str:
    """
    [MCP Tool] Évalue la sévérité d'un symptôme via le serveur MCP.
    Détecte les signes d'alarme (red flags) et retourne une recommandation.
    
    Args:
        symptom: Le symptôme principal
        intensity: Intensité de 1 à 10
        additional_symptoms: Symptômes associés (optionnel)
    
    Returns:
        JSON avec sévérité, red flags détectés, et recommandations de base
    """
    result = asyncio.run(mcp_client.call_tool(
        "check_symptom_severity",
        {
            "symptom": symptom,
            "intensity": intensity,
            "additional_symptoms": additional_symptoms or []
        }
    ))
    return json.dumps(result, ensure_ascii=False, indent=2)


@tool
def mcp_get_interim_care_protocol(
    symptoms_summary: str,
    severity_level: str,
    has_fever: bool = False
) -> str:
    """
    [MCP Tool] Génère un protocole de soins intermédiaires via le serveur MCP.
    
    Args:
        symptoms_summary: Résumé des symptômes
        severity_level: "léger", "modéré" ou "sévère"
        has_fever: Présence de fièvre
    
    Returns:
        JSON avec le protocole de soins structuré
    """
    result = asyncio.run(mcp_client.call_tool(
        "get_interim_care_protocol",
        {
            "symptoms_summary": symptoms_summary,
            "severity_level": severity_level,
            "has_fever": has_fever
        }
    ))
    return json.dumps(result, ensure_ascii=False, indent=2)


@tool
def mcp_generate_report_header(thread_id: str, patient_age: int = None) -> str:
    """
    [MCP Tool] Génère un en-tête standardisé pour le rapport final via MCP.
    
    Args:
        thread_id: ID de la consultation
        patient_age: Âge du patient (optionnel)
    
    Returns:
        JSON avec l'en-tête du rapport
    """
    args = {"thread_id": thread_id}
    if patient_age:
        args["patient_age"] = patient_age
    
    result = asyncio.run(mcp_client.call_tool("generate_report_header", args))
    return json.dumps(result, ensure_ascii=False, indent=2)
