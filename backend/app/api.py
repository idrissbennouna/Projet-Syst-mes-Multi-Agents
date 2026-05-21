import os
import uuid
import traceback
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from langchain_core.messages import HumanMessage
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=BASE_DIR / ".env")

from app.graph import medical_graph
from app.state import MedicalState


app = FastAPI(
    title="Système Médical Multi-Agents",
    description="API d'orientation clinique préliminaire. Usage académique uniquement.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SessionResponse(BaseModel):
    thread_id: str
    message: str

class ConsultationStartRequest(BaseModel):
    thread_id: str
    patient_info: str

class ConsultationResumeRequest(BaseModel):
    thread_id: str
    user_input: str

class ConsultationStateResponse(BaseModel):
    thread_id: str
    status: str
    current_step: Optional[str] = None
    question_count: int
    has_diagnostic_summary: bool
    has_physician_treatment: bool
    has_final_report: bool
    last_message: Optional[str] = None

class ReportResponse(BaseModel):
    thread_id: str
    final_report: Optional[str] = None
    message: str


def _validate_openai_credentials() -> None:
    if not (os.getenv("OPENAI_API_KEY") or os.getenv("OPENAI_ADMIN_KEY")):
        raise HTTPException(status_code=500, detail="Clé OpenAI manquante dans backend/.env")


def _make_config(thread_id: str) -> dict:
    return {
        "configurable": {"thread_id": thread_id},
        "recursion_limit": 50,
    }


def _get_last_ai_message(messages: list) -> Optional[str]:
    for msg in reversed(messages):
        msg_type = getattr(msg, "type", None) or msg.__class__.__name__
        if "ai" in msg_type.lower():
            return msg.content
    return None


def _get_status(state_values: dict) -> str:
    if state_values.get("final_report"):
        return "completed"
    if state_values.get("diagnostic_summary") and not state_values.get("physician_treatment"):
        return "waiting_physician"
    return "in_progress"


@app.post("/sessions/start", response_model=SessionResponse, tags=["Sessions"])
async def start_session():
    thread_id = str(uuid.uuid4())
    return SessionResponse(thread_id=thread_id, message="Session créée.")


@app.post("/consultation/start", tags=["Consultation"])
async def start_consultation(request: ConsultationStartRequest):
    _validate_openai_credentials()
    config = _make_config(request.thread_id)

    initial_state: MedicalState = {
        "messages":       [HumanMessage(content=request.patient_info)],
        "patient_info":   request.patient_info,
        "question_count": 0,
        "patient_qa":     [],
    }

    try:
        result = medical_graph.invoke(initial_state, config=config)
        return {
            "thread_id":      request.thread_id,
            "status":         _get_status(result),
            "message":        _get_last_ai_message(result.get("messages", [])),
            "question_count": result.get("question_count", 0),
            "next_step":      result.get("next"),
        }
    except Exception as e:
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/consultation/resume", tags=["Consultation"])
async def resume_consultation(request: ConsultationResumeRequest):
    _validate_openai_credentials()
    config = _make_config(request.thread_id)

    try:
        current_state = medical_graph.get_state(config)
    except Exception:
        raise HTTPException(status_code=404, detail="Session non trouvée")

    if not current_state or not current_state.values:
        raise HTTPException(status_code=404, detail="Session non trouvée ou vide")

    next_nodes = list(current_state.next or [])

    if "physician_review" in next_nodes:
        medical_graph.update_state(
            config,
            {"physician_treatment": request.user_input},
            as_node="physician_review",
        )
    else:
        medical_graph.update_state(
            config,
            {"messages": [HumanMessage(content=request.user_input)]},
        )

    try:
        result = medical_graph.invoke(None, config=config)
        return {
            "thread_id":        request.thread_id,
            "status":           _get_status(result),
            "message":          _get_last_ai_message(result.get("messages", [])),
            "question_count":   result.get("question_count", 0),
            "has_final_report": bool(result.get("final_report")),
            "next_step":        result.get("next"),
        }
    except Exception as e:
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/consultation/{thread_id}", response_model=ConsultationStateResponse, tags=["Consultation"])
async def get_consultation_state(thread_id: str):
    config = _make_config(thread_id)
    try:
        state = medical_graph.get_state(config)
    except Exception:
        raise HTTPException(status_code=404, detail="Consultation non trouvée")

    if not state or not state.values:
        raise HTTPException(status_code=404, detail="Consultation non trouvée")

    values = state.values
    return ConsultationStateResponse(
        thread_id=thread_id,
        status=_get_status(values),
        current_step=values.get("next"),
        question_count=values.get("question_count", 0),
        has_diagnostic_summary=bool(values.get("diagnostic_summary")),
        has_physician_treatment=bool(values.get("physician_treatment")),
        has_final_report=bool(values.get("final_report")),
        last_message=_get_last_ai_message(values.get("messages", [])),
    )


@app.get("/consultation/{thread_id}/report", response_model=ReportResponse, tags=["Consultation"])
async def get_final_report(thread_id: str):
    config = _make_config(thread_id)
    try:
        state = medical_graph.get_state(config)
    except Exception:
        raise HTTPException(status_code=404, detail="Consultation non trouvée")

    if not state or not state.values:
        raise HTTPException(status_code=404, detail="Consultation non trouvée")

    final_report = state.values.get("final_report")
    if not final_report:
        return ReportResponse(thread_id=thread_id, final_report=None,
                              message="Rapport pas encore disponible.")

    return ReportResponse(thread_id=thread_id, final_report=final_report,
                          message="Rapport final disponible.")


@app.get("/health", tags=["Système"])
async def health_check():
    return {
        "status": "healthy",
        "service": "Système Médical Multi-Agents",
        "disclaimer": "Usage académique uniquement. Ne remplace pas une consultation médicale."
    }