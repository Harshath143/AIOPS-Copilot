# app/notification.py
import logging
import requests
from typing import Tuple
from app.config import SLACK_WEBHOOK, TEAMS_WEBHOOK

logger = logging.getLogger(__name__)

def post_to_slack(text: str, timeout: int = 10) -> Tuple[bool, str]:
    if not SLACK_WEBHOOK:
        return False, "No Slack webhook configured"
    try:
        r = requests.post(SLACK_WEBHOOK, json={"text": text}, timeout=timeout)
        return r.ok, r.text
    except Exception as e:
        logger.exception("Slack notification failed: %s", e)
        return False, str(e)

def post_to_teams(text: str, timeout: int = 10) -> Tuple[bool, str]:
    if not TEAMS_WEBHOOK:
        return False, "No Teams webhook configured"
    try:
        r = requests.post(TEAMS_WEBHOOK, json={"text": text}, timeout=timeout)
        return r.ok, r.text
    except Exception as e:
        logger.exception("Teams notification failed: %s", e)
        return False, str(e)
