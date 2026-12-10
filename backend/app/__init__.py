import os
from pathlib import Path
from dotenv import load_dotenv

# Load backend/.env before any service modules read environment variables
_BACKEND_ENV = Path(__file__).resolve().parent.parent / ".env"
if _BACKEND_ENV.exists():
    load_dotenv(dotenv_path=_BACKEND_ENV, override=False)
