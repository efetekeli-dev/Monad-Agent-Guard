import json
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any


class AuditStore:
    def __init__(self, log_file: str = "audit_logs.jsonl"):
        self.log_path = Path(log_file)
        self.logs: List[Dict[str, Any]] = []
        self._load_existing()

    def _load_existing(self):
        if self.log_path.exists():
            try:
                lines = self.log_path.read_text(encoding="utf-8").splitlines()
                loaded = [json.loads(line) for line in lines if line.strip()]
                self.logs = list(reversed(loaded))
            except Exception:
                self.logs = []

    def add_event(self, scenario: str, prompt: str, status: str, risk_score: int, details: Dict[str, Any]):
        event = {
            "id": len(self.logs) + 1,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "scenario": scenario,
            "prompt": prompt,
            "status": status,  # "ALLOWED_AND_EXECUTED" veya "BLOCKED_BEFORE_AGENT"
            "risk_score": risk_score,
            "details": details,
        }
        self.logs.insert(0, event)
        try:
            with self.log_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(event, ensure_ascii=False) + "\n")
        except Exception:
            pass
        return event

    def get_logs(self) -> List[Dict[str, Any]]:
        return self.logs

    def get_metrics(self) -> Dict[str, Any]:
        total = len(self.logs)
        blocked = sum(1 for item in self.logs if item.get("status") == "BLOCKED_BEFORE_AGENT")
        allowed = sum(1 for item in self.logs if item.get("status") == "ALLOWED_AND_EXECUTED")
        avg_risk = round(
            sum(float(item.get("risk_score", 0)) for item in self.logs) / total, 1
        ) if total else 0.0
        return {
            "total_requests": total,
            "allowed_transfers": allowed,
            "blocked_attacks": blocked,
            "block_rate_percent": round((blocked / total) * 100, 1) if total else 0.0,
            "average_risk_score": avg_risk,
        }


audit_store = AuditStore()
