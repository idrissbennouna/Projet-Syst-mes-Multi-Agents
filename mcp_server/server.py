"""
Serveur MCP (Model Context Protocol) pour les outils médicaux du système.

Ce serveur expose des outils que les agents LangGraph peuvent utiliser
via le protocole MCP.

Lancer avec : python server.py
Port par défaut : 8001
"""
import json
import asyncio
from datetime import datetime
from typing import Optional
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types


# ─── Initialisation du serveur MCP ───────────────────────────────────────────
server = Server("medical-tools-mcp")

# Données simulées (en production : base de données réelle)
SYMPTOM_DATABASE = {
    "fièvre": {
        "red_flags": ["fièvre > 40°C", "méningisme", "purpura"],
        "basic_care": "Antipyrétiques, hydratation, surveillance température"
    },
    "douleur thoracique": {
        "red_flags": ["irradiation bras gauche", "essoufflement", "sueurs froides"],
        "basic_care": "URGENCE - Appeler le 15 immédiatement"
    },
    "toux": {
        "red_flags": ["hémoptysie", "dyspnée sévère", "cyanose"],
        "basic_care": "Repos, hydratation, humidification de l'air"
    },
    "douleur abdominale": {
        "red_flags": ["ventre de bois", "sang dans les selles", "vomissements incoercibles"],
        "basic_care": "Repos, antalgiques légers, éviter les aliments solides"
    },
}

MEDICATION_INTERACTIONS = {
    "aspirine": ["anticoagulants", "ibuprofène", "naproxène"],
    "paracétamol": ["alcool", "warfarine (doses élevées)"],
    "ibuprofène": ["aspirine", "anticoagulants", "corticoïdes"],
}


# ─── Liste des outils disponibles ────────────────────────────────────────────

@server.list_tools()
async def list_tools() -> list[types.Tool]:
    """Liste tous les outils médicaux disponibles via MCP."""
    return [
        types.Tool(
            name="check_symptom_severity",
            description=(
                "Évalue la sévérité d'un symptôme et détecte les signes d'alarme (red flags). "
                "Retourne une recommandation de prise en charge générale."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "symptom": {
                        "type": "string",
                        "description": "Le symptôme principal du patient (ex: fièvre, toux)"
                    },
                    "intensity": {
                        "type": "integer",
                        "description": "Intensité de 1 à 10",
                        "minimum": 1,
                        "maximum": 10
                    },
                    "additional_symptoms": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Symptômes associés éventuels"
                    }
                },
                "required": ["symptom", "intensity"]
            }
        ),
        types.Tool(
            name="get_interim_care_protocol",
            description=(
                "Génère un protocole de soins intermédiaires standardisé basé sur "
                "les symptômes et l'état général du patient."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "symptoms_summary": {
                        "type": "string",
                        "description": "Résumé des symptômes du patient"
                    },
                    "has_fever": {
                        "type": "boolean",
                        "description": "Le patient a-t-il de la fièvre ?"
                    },
                    "severity_level": {
                        "type": "string",
                        "enum": ["léger", "modéré", "sévère"],
                        "description": "Niveau de sévérité global"
                    }
                },
                "required": ["symptoms_summary", "severity_level"]
            }
        ),
        types.Tool(
            name="check_medication_interactions",
            description="Vérifie les interactions médicamenteuses potentielles.",
            inputSchema={
                "type": "object",
                "properties": {
                    "medications": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Liste des médicaments à vérifier"
                    }
                },
                "required": ["medications"]
            }
        ),
        types.Tool(
            name="generate_report_header",
            description="Génère un en-tête standardisé pour le rapport clinique final.",
            inputSchema={
                "type": "object",
                "properties": {
                    "thread_id": {
                        "type": "string",
                        "description": "ID de la consultation"
                    },
                    "patient_age": {
                        "type": "integer",
                        "description": "Âge du patient (optionnel)"
                    }
                },
                "required": ["thread_id"]
            }
        )
    ]


# ─── Implémentation des outils ────────────────────────────────────────────────

@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    """Exécute l'outil MCP demandé."""

    if name == "check_symptom_severity":
        return await _check_symptom_severity(arguments)

    elif name == "get_interim_care_protocol":
        return await _get_interim_care_protocol(arguments)

    elif name == "check_medication_interactions":
        return await _check_medication_interactions(arguments)

    elif name == "generate_report_header":
        return await _generate_report_header(arguments)

    else:
        return [types.TextContent(
            type="text",
            text=f"Outil inconnu : {name}"
        )]


async def _check_symptom_severity(args: dict) -> list[types.TextContent]:
    symptom = args["symptom"].lower()
    intensity = args["intensity"]
    additional = args.get("additional_symptoms", [])

    # Recherche dans la base de données
    symptom_data = None
    for key, data in SYMPTOM_DATABASE.items():
        if key in symptom:
            symptom_data = data
            break

    red_flags_detected = []
    if symptom_data:
        for flag in symptom_data["red_flags"]:
            if any(flag.lower() in s.lower() for s in [symptom] + additional):
                red_flags_detected.append(flag)

    severity = "LÉGER" if intensity <= 3 else "MODÉRÉ" if intensity <= 6 else "SÉVÈRE"
    urgency = "URGENTE" if red_flags_detected or intensity >= 8 else "NON URGENTE"

    result = {
        "symptom": symptom,
        "intensity": intensity,
        "severity_level": severity,
        "urgency": urgency,
        "red_flags_detected": red_flags_detected,
        "basic_care": symptom_data["basic_care"] if symptom_data else "Consulter un médecin",
        "disclaimer": "Ce résultat est indicatif et ne remplace pas un avis médical."
    }

    return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]


async def _get_interim_care_protocol(args: dict) -> list[types.TextContent]:
    symptoms_summary = args["symptoms_summary"]
    has_fever = args.get("has_fever", False)
    severity = args["severity_level"]

    protocol = {
        "timestamp": datetime.now().isoformat(),
        "severity": severity,
        "measures_generales": [
            "Repos au lit",
            "Hydratation : 1,5 à 2L d'eau par jour",
            "Surveillance des symptômes toutes les 4h"
        ],
        "measures_specifiques": [],
        "quand_consulter": "",
        "urgence": False
    }

    if has_fever:
        protocol["measures_specifiques"].append("Surveiller T° toutes les 4h")
        protocol["measures_specifiques"].append("Paracétamol si T° > 38,5°C (selon prescription)")

    if severity == "léger":
        protocol["quand_consulter"] = "Si pas d'amélioration dans 48-72h"
    elif severity == "modéré":
        protocol["quand_consulter"] = "Consultation dans les 24h recommandée"
    else:
        protocol["quand_consulter"] = "Consultation urgente aujourd'hui"
        protocol["urgence"] = True
        protocol["measures_specifiques"].append("Appeler le 15 (SAMU) si aggravation rapide")

    protocol["disclaimer"] = "Protocole indicatif. Validation par médecin requise."

    return [types.TextContent(type="text", text=json.dumps(protocol, ensure_ascii=False, indent=2))]


async def _check_medication_interactions(args: dict) -> list[types.TextContent]:
    medications = [m.lower() for m in args["medications"]]
    interactions_found = []

    for med in medications:
        for key, interactions in MEDICATION_INTERACTIONS.items():
            if key in med:
                conflicting = [m for m in medications if any(i in m for i in interactions)]
                if conflicting:
                    interactions_found.append({
                        "medication": key,
                        "interacts_with": conflicting,
                        "severity": "Attention"
                    })

    result = {
        "medications_checked": medications,
        "interactions_found": interactions_found,
        "has_interactions": len(interactions_found) > 0,
        "disclaimer": "Toujours vérifier avec un pharmacien ou médecin."
    }

    return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]


async def _generate_report_header(args: dict) -> list[types.TextContent]:
    thread_id = args["thread_id"]
    patient_age = args.get("patient_age", "Non renseigné")

    header = {
        "report_id": f"RPT-{thread_id[:8].upper()}",
        "date": datetime.now().strftime("%d/%m/%Y"),
        "time": datetime.now().strftime("%H:%M"),
        "system": "Système Multi-Agents Médical (LangGraph)",
        "version": "1.0.0",
        "type": "Rapport d'orientation clinique préliminaire",
        "patient_ref": f"PAT-{thread_id[:6].upper()}",
        "patient_age": patient_age,
        "status": "PRÉLIMINAIRE",
        "disclaimer": "Usage académique. Ne remplace pas une consultation médicale."
    }

    return [types.TextContent(type="text", text=json.dumps(header, ensure_ascii=False, indent=2))]


# ─── Point d'entrée ───────────────────────────────────────────────────────────

async def main():
    """Lance le serveur MCP via stdio."""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )


if __name__ == "__main__":
    asyncio.run(main())
