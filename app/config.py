# app/config.py
import os
from dotenv import load_dotenv

load_dotenv()

# File paths
LOGS_PATH = os.getenv("LOGS_PATH", "data/mock.json")
RUNBOOKS_PATH = os.getenv("RUNBOOKS_PATH", "data/runbooks.json")

# Embedding model
EMBED_MODEL_NAME = os.getenv("EMBED_MODEL", "all-MiniLM-L6-v2")

# Anomaly detection
Z_TRIGGER = float(os.getenv("Z_TRIGGER", "2.0"))

# Groq API
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")

# Webhooks
SLACK_WEBHOOK = os.getenv("SLACK_WEBHOOK")
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL")
TEAMS_WEBHOOK = os.getenv("TEAMS_WEBHOOK")
