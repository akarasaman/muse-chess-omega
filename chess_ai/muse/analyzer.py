"""Optional Muse integration boundary.

Keep provider-specific API code here. Do not place API keys in source files.
The training loop must remain usable when Muse is unavailable.
"""
import os

class MuseAnalyzer:
    def __init__(self, enabled=False):
        self.enabled = bool(enabled)
        self.api_key = os.getenv("META_API_KEY")

    def analyze_pgn(self, pgn_text, engine_summary=None):
        if not self.enabled:
            return {
                "status": "disabled",
                "note": "Muse analysis is optional; the RL training pipeline works without it."
            }
        if not self.api_key:
            return {"status": "missing_key", "note": "Set META_API_KEY in the runtime environment."}
        return {
            "status": "adapter_not_configured",
            "note": "Implement the current Meta API request/response contract here after verifying the chosen model endpoint."
        }
