# app/app.py
import logging
from fastapi import FastAPI, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from app.models import AskRequest, AskResponse, HealthResponse, CoachResult
from app.embeddings import EmbeddingIndex
from app.utils import load_json, compute_error_rate_zscore
from app.prompts import build_incident_coach_prompt
from app.groq_client import ask_groq
from app.notification import post_to_slack, post_to_teams
from app.config import Z_TRIGGER, LOGS_PATH

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(title="AIOps Copilot", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten in production
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global index instance
index = EmbeddingIndex()

@app.on_event("startup")
def startup_event():
    logger.info("Starting AIOps Copilot: building embeddings/index...")
    index.build_from_files()
    logger.info("Startup complete.")

@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest, background_tasks: BackgroundTasks):
    logger.info("Received query: %s", req.query)

    results = index.search(req.query, k=6)
    answer_text = "\n".join([r["text"] for r in results])
    citations = [r["meta"] for r in results]

    # Load logs to compute z-score (fresh each request)
    logs = load_json(LOGS_PATH)
    z_info = compute_error_rate_zscore(logs)

    coach_post = None

    if z_info.get("z", 0.0) > Z_TRIGGER:
        logger.warning("Anomaly detected (z=%.2f). Building coach prompt.", z_info["z"])
        top_logs = [r["text"] for r in results if r["meta"].get("type") == "log"][:3]
        top_runbooks = [r["text"] for r in results if r["meta"].get("type") == "runbook"][:2]
        prompt = build_incident_coach_prompt(z_info, top_logs, top_runbooks)

        coach_text = ask_groq(prompt)

        # Parse numbered lines, enforce up to 5
        steps = [line.strip() for line in coach_text.splitlines() if line.strip()]
        # Keep only lines that start with a digit (1., 1), or '1. ' etc.
        steps = [s for s in steps if s and s[0].isdigit()][:5]

        if not steps:
            # fallback default steps
            steps = [
                "1. Check system health dashboard",
                "2. Check recent deploys",
                "3. Check DB connectivity",
                "4. Check service logs for stack traces",
                "5. Escalate to on-call SRE",
            ]

        # Fire-and-forget notifications via background tasks
        background_tasks.add_task(post_to_slack, "\n".join(steps))
        background_tasks.add_task(post_to_teams, "\n".join(steps))

        coach_post = CoachResult(steps=steps, text="\n".join(steps))

    return AskResponse(
        answer=answer_text,
        citations=citations,
        z_info=z_info,
        coach_triggered=coach_post is not None,
        coach_result=coach_post,
    )

@app.get("/health", response_model=HealthResponse)
def health():
    # return corpus size (if index built)
    corpus_size = len(index.corpus) if index and index.corpus else 0
    return HealthResponse(status="ok", corpus_size=corpus_size)
