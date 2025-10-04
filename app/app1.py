import logging
from fastapi import FastAPI, BackgroundTasks, Request
from fastapi.middleware.cors import CORSMiddleware
from app.models import AskRequest, AskResponse, HealthResponse, CoachResult
from app.embeddings import EmbeddingIndex
from app.utils import load_json, compute_error_rate_zscore
from app.prompts import build_incident_coach_prompt
from app.groq_client import ask_groq
from app.notification import post_to_slack, post_to_teams
from app.config import Z_TRIGGER, LOGS_PATH
from app.slack_client import send_to_slack  # new import for Slack output

# ------------------------- Logging Setup -------------------------
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# ------------------------- App Initialization -------------------------
app = FastAPI(title="AIOps Copilot", version="1.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO: tighten in production
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global Embedding Index
index = EmbeddingIndex()


# ------------------------- Startup -------------------------
@app.on_event("startup")
def startup_event():
    logger.info("🚀 Starting AIOps Copilot... building embeddings/index.")
    index.build_from_files()
    logger.info("✅ Startup complete.")


# ------------------------- Core Endpoint -------------------------
@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest, background_tasks: BackgroundTasks):
    logger.info("📩 Received query: %s", req.query)

    # 1️⃣ Retrieve top matches
    results = index.search(req.query, k=6)
    answer_text = "\n".join([r["text"] for r in results])
    citations = [r["meta"] for r in results]

    # 2️⃣ Load logs for anomaly detection
    logs = load_json(LOGS_PATH)
    z_info = compute_error_rate_zscore(logs)

    coach_post = None

    # 3️⃣ If anomaly detected — trigger coach guidance
    if z_info.get("z", 0.0) > Z_TRIGGER:
        logger.warning("⚠️ Anomaly detected (z=%.2f). Building incident coach prompt.", z_info["z"])

        top_logs = [r["text"] for r in results if r["meta"].get("type") == "log"][:3]
        top_runbooks = [r["text"] for r in results if r["meta"].get("type") == "runbook"][:2]
        prompt = build_incident_coach_prompt(z_info, top_logs, top_runbooks)

        coach_text = ask_groq(prompt)

        # Parse Groq output into clean steps
        steps = [line.strip() for line in coach_text.splitlines() if line.strip()]
        steps = [s for s in steps if s[0].isdigit()] if steps else []
        steps = steps[:5] if steps else [
            "1. Check system health dashboard",
            "2. Check recent deploys",
            "3. Check DB connectivity",
            "4. Check service logs for stack traces",
            "5. Escalate to on-call SRE",
        ]

        # Fire background tasks (Slack & Teams)
        step_text = "\n".join(steps)
        background_tasks.add_task(post_to_slack, step_text)
        background_tasks.add_task(post_to_teams, step_text)

        coach_post = CoachResult(steps=steps, text=step_text)

    # 4️⃣ Return structured result
    return AskResponse(
        answer=answer_text,
        citations=citations,
        z_info=z_info,
        coach_triggered=coach_post is not None,
        coach_result=coach_post,
    )


# ------------------------- Slack Integration -------------------------
@app.post("/slack/events")
async def slack_events(request: Request, background_tasks: BackgroundTasks):
    """
    Handles incoming messages from Slack → Runs full AIOps pipeline → Posts response to Slack
    """
    data = await request.json()

    # 1️⃣ Slack verification challenge
    if "challenge" in data:
        return {"challenge": data["challenge"]}

    # 2️⃣ Extract event info
    event = data.get("event", {})
    if event.get("type") == "message" and "bot_id" not in event:
        user_message = event.get("text", "")
        user_id = event.get("user", "unknown")
        logger.info(f"💬 Slack message from {user_id}: {user_message}")

        # Run the same logic as `/ask`
        req = AskRequest(query=user_message)
        response = ask(req, background_tasks)

        # Format Slack reply
        formatted = (
            f"*AIOps Copilot Response*\n"
            f"> 🧠 *Answer:* {response.answer}\n"
            f"> 📊 *Z-Score:* {response.z_info.get('z', 0.0):.2f}\n"
        )

        if response.coach_triggered and response.coach_result:
            formatted += "\n*🧩 Incident Coach Steps:*\n" + "\n".join(response.coach_result.steps)

        # Send back to Slack
        background_tasks.add_task(send_to_slack, formatted)

    return {"ok": True}


# ------------------------- Health Check -------------------------
@app.get("/health", response_model=HealthResponse)
def health():
    corpus_size = len(index.corpus) if index and index.corpus else 0
    return HealthResponse(status="ok", corpus_size=corpus_size)
