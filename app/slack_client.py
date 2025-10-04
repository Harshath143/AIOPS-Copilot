import os
import requests
from dotenv import load_dotenv

load_dotenv()
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL")

def send_to_slack(message: str):
    """Post a message to Slack via webhook."""
    if not SLACK_WEBHOOK_URL:
        print("⚠️ Missing Slack webhook URL.")
        return

    payload = {"text": message}
    try:
        resp = requests.post(SLACK_WEBHOOK_URL, json=payload)
        if resp.status_code != 200:
            print(f"⚠️ Slack error: {resp.status_code}, {resp.text}")
    except Exception as e:
        print(f"⚠️ Slack post failed: {e}")
