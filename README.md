# 🏥 Système Médical Multi-Agents avec LangGraph

> Projet académique — Pr. Mohamed YOUSSFI  
> ⚠️ Ce système est un exercice pédagogique. Il ne remplace pas une consultation médicale.

## 📋 Description

Application multi-agents basée sur **LangGraph** simulant un workflow d'orientation clinique préliminaire.

### Agents implémentés
| Agent | Rôle |
|-------|------|
| **Supervisor** | Orchestre le workflow et route entre les agents |
| **DiagnosticAgent** | Pose 5 questions au patient, produit une synthèse clinique |
| **PhysicianReview** | Human-in-the-Loop — le médecin valide et propose un traitement |
| **ReportAgent** | Génère le rapport final structuré |

### Workflow

```
START → Supervisor → DiagnosticAgent (boucle 5 questions)
      → Supervisor → PhysicianReview [INTERRUPT — Human-in-the-Loop]
      → Supervisor → ReportAgent → Supervisor → END
```

---

## 🏗️ Architecture

```
medical_multiagent/
├── backend/
│   ├── app/
│   │   ├── graph.py           # Graphe LangGraph principal
│   │   ├── state.py           # MedicalState (état partagé)
│   │   ├── api.py             # API FastAPI
│   │   ├── nodes/
│   │   │   ├── supervisor.py
│   │   │   ├── diagnostic_agent.py
│   │   │   ├── physician_review.py
│   │   │   └── report_agent.py
│   │   └── tools/
│   │       ├── patient_tools.py   # Tools patient (ask_patient)
│   │       ├── care_tools.py      # Tools soins (recommend_interim_care)
│   │       └── mcp_client.py      # Client MCP
│   ├── main.py
│   ├── langgraph.json         # Config LangGraph Studio
│   ├── requirements.txt
│   └── .env.example
├── mcp_server/
│   └── server.py              # Serveur MCP (outils médicaux)
├── frontend/
│   └── app.py                 # Interface Streamlit (4 écrans)
└── README.md
```

---

## 🚀 Installation et Démarrage

### Prérequis
- Python 3.11+
- Une clé API OpenAI (ou modèle local via Ollama)
- (Optionnel) Clé LangSmith pour LangGraph Studio

### 1. Cloner et préparer l'environnement

```bash
git clone <votre-repo>
cd medical_multiagent

# Créer un environnement virtuel
python -m venv venv
source venv/bin/activate  # Linux/macOS
# ou : venv\Scripts\activate  # Windows

# Installer les dépendances
cd backend
pip install -r requirements.txt
```

### 2. Configurer les variables d'environnement

```bash
cp backend/.env.example backend/.env
# Éditer .env et ajouter votre OPENAI_API_KEY
```

### 3. Lancer le Backend (FastAPI)

```bash
cd backend
python main.py
```

L'API est accessible sur : `http://localhost:8002`  
Documentation interactive : `http://localhost:8000/docs`

### 4. Lancer le Serveur MCP

```bash
# Dans un autre terminal
cd medical_multiagent
python mcp_server/server.py
```

### 5. Lancer le Frontend (Streamlit)

```bash
# Dans un autre terminal
cd frontend
streamlit run app.py
```

Le frontend est accessible sur : `http://localhost:8501`

### 6. Tester dans LangGraph Studio

```bash
cd backend
# Installer LangGraph CLI
pip install langgraph-cli

# Lancer LangGraph Studio
langgraph dev
```

---

## 🔌 API FastAPI — Endpoints

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| `POST` | `/sessions/start` | Créer une nouvelle session |
| `POST` | `/consultation/start` | Démarrer une consultation |
| `POST` | `/consultation/resume` | Reprendre (réponse patient ou médecin) |
| `GET` | `/consultation/{thread_id}` | État courant |
| `GET` | `/consultation/{thread_id}/report` | Rapport final |
| `GET` | `/health` | Santé de l'API |

### Exemple d'utilisation avec curl

```bash
# 1. Créer une session
curl -X POST http://localhost:8000/sessions/start
# → {"thread_id": "abc123..."}

# 2. Démarrer une consultation
curl -X POST http://localhost:8000/consultation/start \
  -H "Content-Type: application/json" \
  -d '{"thread_id": "abc123", "patient_info": "Fièvre depuis 2 jours"}'

# 3. Répondre aux questions
curl -X POST http://localhost:8000/consultation/resume \
  -H "Content-Type: application/json" \
  -d '{"thread_id": "abc123", "user_input": "38.5°C depuis hier soir"}'

# 4. Validation médecin (Human-in-the-Loop)
curl -X POST http://localhost:8000/consultation/resume \
  -H "Content-Type: application/json" \
  -d '{"thread_id": "abc123", "user_input": "Paracétamol 1g/6h, repos 3 jours"}'

# 5. Récupérer le rapport
curl http://localhost:8000/consultation/abc123/report
```

---

## 🧰 Outils MCP

Le serveur MCP expose 4 outils :

| Outil | Description |
|-------|-------------|
| `check_symptom_severity` | Évalue la sévérité d'un symptôme, détecte les red flags |
| `get_interim_care_protocol` | Génère un protocole de soins intermédiaires |
| `check_medication_interactions` | Vérifie les interactions médicamenteuses |
| `generate_report_header` | Génère l'en-tête standardisé du rapport |

---

## 🧪 Jeux de Tests

### Cas 1 — Syndrome respiratoire simple
```
Motif : "Je tousse beaucoup depuis 3 jours avec de la fièvre à 38.5°C"
Résultat attendu : Pas de red flags, recommandation repos + antipyrétiques
```

### Cas 2 — Cas avec Red Flags
```
Motif : "Douleur thoracique intense depuis 1h avec essoufflement"
Résultat attendu : Red flags détectés, consultation urgente recommandée
```

### Cas 3 — Cas bénin
```
Motif : "Léger mal de tête depuis ce matin, pas d'autres symptômes"
Résultat attendu : Faible sévérité, mesures simples recommandées
```

---

## 🖥️ LangGraph Studio

Pour visualiser le graphe dans LangGraph Studio :

```bash
cd backend
langgraph dev
# Ouvrir : https://smith.langchain.com/studio
```

Ce que vous pourrez observer :
- ✅ Les transitions entre nœuds (Supervisor → DiagnosticAgent → ...)
- ✅ L'interruption au niveau de PhysicianReview (Human-in-the-Loop)
- ✅ Les états intermédiaires (question_count, diagnostic_summary, etc.)
- ✅ Les messages échangés entre agents

---

## 📦 Technologies utilisées

- **LangGraph** — Orchestration du workflow multi-agents
- **LangChain** — Framework LLM et tools
- **OpenAI GPT-4o-mini** — Modèle de langage
- **FastAPI** — API REST
- **MCP** — Model Context Protocol pour les outils
- **Streamlit** — Interface utilisateur
- **Pydantic** — Validation des données

---

## ⚖️ Mentions légales et éthiques

- Ce système est un **exercice académique** uniquement
- Il ne constitue **pas** un dispositif médical
- Il ne fournit **pas** de diagnostic définitif
- Les termes utilisés : *orientation clinique préliminaire*, *synthèse clinique*
- **En cas d'urgence médicale : appelez le 15 (SAMU) ou le 18 (Pompiers)**

---

## 📝 Critères d'évaluation couverts

| Critère | Implémentation |
|---------|---------------|
| Architecture LangGraph | ✅ StateGraph avec 4 nœuds |
| Supervisor | ✅ Routing conditionnel |
| Agents métiers | ✅ DiagnosticAgent + ReportAgent |
| Human-in-the-Loop | ✅ interrupt_before=["physician_review"] |
| Tools | ✅ ask_patient, recommend_interim_care, detect_red_flags |
| MCP | ✅ Serveur MCP avec 4 outils |
| FastAPI | ✅ 5 endpoints + CORS |
| Frontend Streamlit | ✅ 4 écrans |
| LangGraph Studio | ✅ langgraph.json configuré |

---

*Projet réalisé dans le cadre du cours de Pr. Mohamed YOUSSFI*
