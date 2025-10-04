# app/prompts.py
from typing import List, Dict, Any

def build_incident_coach_prompt(z_info: Dict[str, Any], top_logs: List[str], top_runbooks: List[str]) -> str:
    return (
        "You are an incident coach. Based on the context below, output EXACTLY five numbered steps "
        "the on-call engineer should check first.\n\n"
        f"z-score: {z_info.get('z', 0.0):.2f}, latest_minute: {z_info.get('latest_min')}, errors: {z_info.get('latest_count')}\n\n"
        "Top logs:\n" + "\n".join(top_logs) + "\n\n"
        "Runbooks:\n" + "\n".join(top_runbooks) + "\n\n"
        "Strict format:\n"
        "1. step one\n"
        "2. step two\n"
        "3. step three\n"
        "4. step four\n"
        "5. step five"
    )
