import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

DATA_DIR = Path(os.getenv("DATA_DIR", ROOT / "01_synthetic_data" / "UrbanNest_Synthetic_Data"))
DB_PATH = Path(os.getenv("DATABASE_PATH", ROOT / "data" / "urbannest.db"))
QDRANT_PATH = Path(os.getenv("QDRANT_PATH", ROOT / "data" / "qdrant"))
AUDIO_DIR = Path(os.getenv("AUDIO_DIR", ROOT / "exports" / "audio"))

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:1b")
OLLAMA_NUM_GPU = int(os.getenv("OLLAMA_NUM_GPU", "0"))
OLLAMA_NUM_THREAD = int(os.getenv("OLLAMA_NUM_THREAD", "8"))
LIVE_DIAL_ALLOWED = os.getenv("LIVE_DIAL_ALLOWED", "false").lower() == "true"
# UrbanNest application-level consent validity window (in days).
# NOTE: This is an internal application policy default, NOT a universal legal
# validity period; business/compliance sign-off is required before production use.
CONSENT_MAX_AGE_DAYS = int(os.getenv("CONSENT_MAX_AGE_DAYS", "365"))
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
SARVAM_API_KEY = os.getenv("SARVAM_API_KEY", "")
DEFAULT_TARGET_PHONE = os.getenv("DEFAULT_TARGET_PHONE", "+919999999999")
DEFAULT_WEBHOOK_URL = os.getenv("DEFAULT_WEBHOOK_URL", "https://your-ngrok-url.ngrok-free.dev")

# Operator API authentication & Twilio webhook security (never hardcoded in frontend)
OPERATOR_API_TOKEN = os.getenv("URBANNEST_OPERATOR_TOKEN", "").strip()
TWILIO_WEBHOOK_BASE_URL = os.getenv("TWILIO_WEBHOOK_BASE_URL", "").strip().rstrip("/")
TRUST_PROXY_HEADERS = os.getenv("TRUST_PROXY_HEADERS", "false").lower() == "true"
TRUSTED_PROXY_IPS = frozenset(
    ip.strip()
    for ip in os.getenv("TRUSTED_PROXY_IPS", "127.0.0.1,::1").split(",")
    if ip.strip()
)
CORS_ALLOWED_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if origin.strip()
]
ENABLE_API_DOCS = os.getenv("ENABLE_API_DOCS", "true").lower() == "true"

for folder in (DB_PATH.parent, QDRANT_PATH, ROOT / "logs", ROOT / "exports", AUDIO_DIR, ROOT / "reports"):
    folder.mkdir(parents=True, exist_ok=True)
