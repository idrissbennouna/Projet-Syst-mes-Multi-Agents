"""
Point d'entrée principal du backend.
Lancer avec : python main.py
"""
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(dotenv_path=BASE_DIR / ".env")

from app.api import app

if __name__ == "__main__":
    import uvicorn
    host = os.getenv("API_HOST", "127.0.0.1")
    port = int(os.getenv("API_PORT", 8002))
    reload_mode = os.getenv("API_RELOAD", "True").lower() in ("1", "true", "yes")
    uvicorn.run("main:app", host=host, port=port, reload=reload_mode)
