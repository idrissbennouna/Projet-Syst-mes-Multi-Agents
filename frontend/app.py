"""
Frontend Streamlit pour le système médical multi-agents.

4 écrans :
1. Saisie du cas patient initial
2. Questions/Réponses patient
3. Revue médecin (Human-in-the-Loop)
4. Rapport final

Lancer avec : streamlit run app.py
"""
import streamlit as st
import requests
import json

# ─── Configuration ────────────────────────────────────────────────────────────
API_BASE_URL = "http://localhost:8002"

st.set_page_config(
    page_title="Système Médical Multi-Agents",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── CSS Personnalisé ─────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(135deg, #1e3a5f, #2d6a9f);
        color: white;
        padding: 20px;
        border-radius: 10px;
        margin-bottom: 20px;
        text-align: center;
    }
    .disclaimer {
        background: #fff3cd;
        border: 1px solid #ffc107;
        border-radius: 8px;
        padding: 10px 15px;
        margin: 10px 0;
        font-size: 0.85em;
    }
    .step-card {
        background: #f8f9fa;
        border-left: 4px solid #2d6a9f;
        padding: 15px;
        border-radius: 0 8px 8px 0;
        margin: 10px 0;
    }
    .success-card {
        background: #d4edda;
        border: 1px solid #28a745;
        border-radius: 8px;
        padding: 15px;
        margin: 10px 0;
    }
    .physician-card {
        background: #e8f4f8;
        border: 1px solid #17a2b8;
        border-radius: 8px;
        padding: 15px;
        margin: 10px 0;
    }
    .report-box {
        background: #1a1a2e;
        color: #e0e0e0;
        font-family: monospace;
        padding: 20px;
        border-radius: 8px;
        white-space: pre-wrap;
        font-size: 0.85em;
        max-height: 500px;
        overflow-y: auto;
    }
</style>
""", unsafe_allow_html=True)


# ─── En-tête ─────────────────────────────────────────────────────────────────
st.markdown("""
<div class="main-header">
    <h1>🏥 Système Médical Multi-Agents</h1>
    <p>Orientation clinique préliminaire — Usage académique uniquement</p>
</div>
""", unsafe_allow_html=True)

st.markdown("""
<div class="disclaimer">
    ⚠️ <strong>Avertissement :</strong> Ce système est un exercice académique basé sur LangGraph.
    Il ne pose pas de diagnostic médical définitif et ne remplace pas une consultation médicale.
    En cas d'urgence, appelez le <strong>15 (SAMU)</strong>.
</div>
""", unsafe_allow_html=True)


# ─── Sidebar — Statut de la session ──────────────────────────────────────────
with st.sidebar:
    st.header("📊 Statut de la Session")
    
    if st.session_state.get("thread_id"):
        st.success(f"🔗 Session active")
        st.code(st.session_state.thread_id[:8] + "...", language=None)
        
        step_map = {
            "screen_1": "1️⃣ Saisie patient",
            "screen_2": "2️⃣ Questions médicales",
            "screen_3": "3️⃣ Revue médecin",
            "screen_4": "4️⃣ Rapport final",
        }
        current = st.session_state.get("screen", "screen_1")
        for screen, label in step_map.items():
            if screen == current:
                st.markdown(f"**→ {label}**")
            else:
                st.markdown(f"  {label}")
        
        q_count = st.session_state.get("question_count", 0)
        st.progress(q_count / 5, text=f"Questions : {q_count}/5")
    else:
        st.info("Aucune session active")
    
    st.divider()
    st.markdown("**Technologies**")
    st.markdown("• LangGraph + LangChain")
    st.markdown("• FastAPI")
    st.markdown("• MCP Server")
    st.markdown("• Streamlit")


# ─── Initialisation de l'état Streamlit ──────────────────────────────────────
if "screen" not in st.session_state:
    st.session_state.screen = "screen_1"
if "thread_id" not in st.session_state:
    st.session_state.thread_id = None
if "messages" not in st.session_state:
    st.session_state.messages = []
if "question_count" not in st.session_state:
    st.session_state.question_count = 0
if "waiting_physician" not in st.session_state:
    st.session_state.waiting_physician = False


# ─── Helpers API ─────────────────────────────────────────────────────────────

def api_call(method: str, endpoint: str, data: dict = None) -> dict:
    """Effectue un appel API et retourne la réponse."""
    url = f"{API_BASE_URL}{endpoint}"
    try:
        if method == "GET":
            r = requests.get(url, timeout=60)
        else:
            r = requests.post(url, json=data, timeout=60)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        st.error("❌ Impossible de contacter l'API. Vérifiez que le backend est lancé (uvicorn app.api:app).")
        return {}
    except Exception as e:
        st.error(f"❌ Erreur API : {str(e)}")
        return {}


def set_patient_info_input(text: str) -> None:
    """Met à jour le champ de saisie du motif de consultation."""
    st.session_state.patient_info_input = text


# ═══════════════════════════════════════════════════════════════════════════════
# ÉCRAN 1 — Saisie du cas patient initial
# ═══════════════════════════════════════════════════════════════════════════════
if st.session_state.screen == "screen_1":
    st.header("📋 Écran 1 — Nouvelle Consultation")
    
    st.markdown('<div class="step-card">Décrivez brièvement votre motif de consultation. Le système posera ensuite 5 questions pour mieux comprendre votre situation.</div>', unsafe_allow_html=True)
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        patient_info = st.text_area(
            "Motif de consultation initial",
            placeholder="Ex: J'ai de la fièvre depuis 2 jours avec des douleurs musculaires...",
            height=120,
            key="patient_info_input"
        )
        
        # Exemples de cas de test
        st.markdown("**Exemples de cas (jeux de tests) :**")
        col_a, col_b, col_c = st.columns(3)
        
        with col_a:
            st.button(
                "🤧 Cas 1 — Respiratoire",
                use_container_width=True,
                on_click=set_patient_info_input,
                args=("Je tousse beaucoup depuis 3 jours avec de la fièvre à 38.5°C",),
            )

        with col_b:
            st.button(
                "🚨 Cas 2 — Red Flags",
                use_container_width=True,
                on_click=set_patient_info_input,
                args=("Douleur thoracique intense depuis 1h avec essoufflement",),
            )

        with col_c:
            st.button(
                "😊 Cas 3 — Bénin",
                use_container_width=True,
                on_click=set_patient_info_input,
                args=("Léger mal de tête depuis ce matin, pas d'autres symptômes",),
            )
    
    with col2:
        st.markdown("**Workflow du système :**")
        st.markdown("""
        ```
        START
          │
          ▼
        Supervisor
          │
          ▼
        DiagnosticAgent
          │ (5 questions)
          ▼
        Supervisor
          │
          ▼
        PhysicianReview ← VOUS
          │ (Human-in-Loop)
          ▼
        Supervisor
          │
          ▼
        ReportAgent
          │
          ▼
        END
        ```
        """)
    
    st.divider()
    
    if st.button("🚀 Démarrer la Consultation", type="primary", use_container_width=True):
        if not patient_info or len(patient_info.strip()) < 10:
            st.warning("Veuillez décrire votre motif de consultation (au moins 10 caractères).")
        else:
            with st.spinner("Démarrage de la consultation..."):
                # Créer une session
                session = api_call("POST", "/sessions/start")
                if session:
                    thread_id = session.get("thread_id")
                    st.session_state.thread_id = thread_id
                    
                    # Démarrer la consultation
                    result = api_call("POST", "/consultation/start", {
                        "thread_id": thread_id,
                        "patient_info": patient_info
                    })
                    
                    if result:
                        st.session_state.messages = [
                            {"role": "system", "content": f"📋 Motif : {patient_info}"},
                            {"role": "assistant", "content": result.get("message", "")},
                        ]
                        st.session_state.question_count = result.get("question_count", 0)
                        st.session_state.screen = "screen_2"
                        st.rerun()


# ═══════════════════════════════════════════════════════════════════════════════
# ÉCRAN 2 — Questions / Réponses Patient
# ═══════════════════════════════════════════════════════════════════════════════
elif st.session_state.screen == "screen_2":
    st.header("💬 Écran 2 — Questions Médicales")
    
    q_count = st.session_state.question_count
    st.progress(q_count / 5, text=f"Question {q_count}/5 complétées")
    
    # Afficher l'historique des messages
    for msg in st.session_state.messages:
        if msg["role"] == "assistant":
            with st.chat_message("assistant", avatar="🤖"):
                st.markdown(msg["content"])
        elif msg["role"] == "user":
            with st.chat_message("user", avatar="👤"):
                st.markdown(msg["content"])
        elif msg["role"] == "system":
            st.info(msg["content"])
    
    # Input de réponse patient (seulement si on attend encore des réponses)
    if q_count < 5:
        patient_response = st.chat_input("Votre réponse...")
        
        if patient_response:
            # Ajouter la réponse à l'historique
            st.session_state.messages.append({"role": "user", "content": patient_response})
            
            with st.spinner("Le système analyse votre réponse..."):
                result = api_call("POST", "/consultation/resume", {
                    "thread_id": st.session_state.thread_id,
                    "user_input": patient_response
                })
            
            if result:
                ai_msg = result.get("message", "")
                st.session_state.messages.append({"role": "assistant", "content": ai_msg})
                st.session_state.question_count = result.get("question_count", q_count)
                
                # Vérifier si on passe à la revue médecin
                if result.get("status") == "waiting_physician" or result.get("next_step") == "physician_review":
                    st.session_state.screen = "screen_3"
                
                st.rerun()
    else:
        # 5 questions posées, vérifier le statut
        with st.spinner("Préparation du dossier pour le médecin..."):
            result = api_call("POST", "/consultation/resume", {
                "thread_id": st.session_state.thread_id,
                "user_input": ""
            })
        if result and result.get("status") == "waiting_physician":
            st.session_state.screen = "screen_3"
            st.rerun()


# ═══════════════════════════════════════════════════════════════════════════════
# ÉCRAN 3 — Revue Médecin (Human-in-the-Loop)
# ═══════════════════════════════════════════════════════════════════════════════
elif st.session_state.screen == "screen_3":
    st.header("👨‍⚕️ Écran 3 — Revue du Médecin Traitant")
    
    st.markdown('<div class="physician-card"><strong>🔔 Action requise :</strong> Le système a analysé le dossier patient. En tant que médecin traitant, veuillez examiner la synthèse clinique et saisir votre traitement ou conduite à tenir.</div>', unsafe_allow_html=True)
    
    # Récupérer l'état courant pour afficher la synthèse
    with st.spinner("Chargement du dossier patient..."):
        state = api_call("GET", f"/consultation/{st.session_state.thread_id}")
    
    if state:
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.subheader("📋 Synthèse Clinique Préliminaire (IA)")
            last_message = state.get("last_message", "")
            if last_message:
                st.markdown(f"```\n{last_message}\n```")
        
        with col2:
            st.subheader("✍️ Votre Décision Médicale")
            st.markdown("*En tant que médecin traitant, proposez votre traitement ou conduite à tenir :*")
            
            physician_input = st.text_area(
                "Traitement / Conduite à tenir",
                placeholder=(
                    "Ex: Prescrit : Paracétamol 1g toutes les 6h pendant 3 jours.\n"
                    "Repos à domicile. Contrôle dans 48h si pas d'amélioration.\n"
                    "Arrêt de travail 3 jours. NFS + CRP si fièvre persistante."
                ),
                height=200,
                key="physician_treatment"
            )
            
            if st.button("✅ Valider et Générer le Rapport Final", type="primary", use_container_width=True):
                if not physician_input or len(physician_input.strip()) < 10:
                    st.warning("Veuillez saisir votre traitement ou conduite à tenir.")
                else:
                    with st.spinner("Génération du rapport final en cours..."):
                        result = api_call("POST", "/consultation/resume", {
                            "thread_id": st.session_state.thread_id,
                            "user_input": physician_input
                        })
                    
                    if result:
                        st.session_state.screen = "screen_4"
                        st.rerun()


# ═══════════════════════════════════════════════════════════════════════════════
# ÉCRAN 4 — Rapport Final
# ═══════════════════════════════════════════════════════════════════════════════
elif st.session_state.screen == "screen_4":
    st.header("📄 Écran 4 — Rapport Final")
    
    st.markdown('<div class="success-card">✅ La consultation est terminée. Le rapport d\'orientation clinique préliminaire a été généré.</div>', unsafe_allow_html=True)
    
    with st.spinner("Chargement du rapport final..."):
        report_data = api_call("GET", f"/consultation/{st.session_state.thread_id}/report")
    
    if report_data and report_data.get("final_report"):
        report = report_data["final_report"]
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            st.subheader("Rapport d'Orientation Clinique Préliminaire")
            st.markdown(f'<div class="report-box">{report}</div>', unsafe_allow_html=True)
        
        with col2:
            st.subheader("Actions")
            
            # Téléchargement du rapport
            st.download_button(
                label="📥 Télécharger le Rapport",
                data=report,
                file_name=f"rapport_clinique_{st.session_state.thread_id[:8]}.txt",
                mime="text/plain",
                use_container_width=True
            )
            
            st.divider()
            
            # Résumé de la consultation
            st.markdown("**Résumé de la consultation :**")
            st.markdown(f"• Questions posées : **5/5**")
            st.markdown(f"• Synthèse IA : ✅")
            st.markdown(f"• Validation médecin : ✅")
            st.markdown(f"• Rapport généré : ✅")
            
            st.divider()
            
            # Nouvelle consultation
            if st.button("🔄 Nouvelle Consultation", use_container_width=True):
                for key in ["screen", "thread_id", "messages", "question_count", "waiting_physician"]:
                    if key in st.session_state:
                        del st.session_state[key]
                st.rerun()
        
        # Avertissement légal
        st.markdown("""
        <div class="disclaimer">
            ⚠️ <strong>Rappel important :</strong> Ce rapport est généré par un système académique.
            Il ne constitue pas un diagnostic médical définitif et ne remplace pas une consultation
            avec un professionnel de santé. Ce document est produit à titre d'exercice pédagogique uniquement.
        </div>
        """, unsafe_allow_html=True)
    
    else:
        st.warning("Le rapport n'est pas encore disponible. Le workflow est peut-être encore en cours.")
        if st.button("🔄 Actualiser"):
            st.rerun()
