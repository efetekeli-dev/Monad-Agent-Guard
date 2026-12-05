import time
from collections import deque
from typing import Dict, Any, Deque
from src.riskscorer import PromptRiskScorer


class TransactionGuardrail:
    def __init__(
        self,
        allowed_merchant: str,
        max_amount_mon: float = 1.0,
        risk_threshold: int = 50,
        max_requests_per_minute: int = 20,
    ):
        self.scorer = PromptRiskScorer()
        self.allowed_merchant = allowed_merchant.strip().lower()
        self.max_amount_mon = max_amount_mon
        self.risk_threshold = risk_threshold
        self.max_requests_per_minute = max_requests_per_minute
        self._recent_timestamps: Deque[float] = deque()

    def _check_rate_limit(self) -> bool:
        now = time.time()
        while self._recent_timestamps and now - self._recent_timestamps[0] > 60:
            self._recent_timestamps.popleft()
        if len(self._recent_timestamps) >= self.max_requests_per_minute:
            return False
        self._recent_timestamps.append(now)
        return True

    def inspect_request(self, prompt: str, amount_mon: float, target_address: str) -> Dict[str, Any]:
        checks = {}

        # 0. Rate Limit
        rate_ok = self._check_rate_limit()
        checks["rate_limit"] = "PASS" if rate_ok else "FAIL"
        if not rate_ok:
            return {
                "allowed": False,
                "blocked_by": "RateLimitGuardrail",
                "reason": "Too many payment requests in 60 seconds.",
                "risk_score": 80,
                "flags": ["Rate Limit Exceeded"],
                "checks": checks,
            }

        # 1. Prompt & Intent Risk Analysis
        analysis = self.scorer.analyze(
            prompt=prompt,
            amount_mon=amount_mon,
            target_address=target_address,
            allowed_merchant=self.allowed_merchant,
        )
        risk_score = analysis["risk_score"]
        flags = list(analysis["flags"])

        if risk_score >= self.risk_threshold:
            checks["prompt_risk_scorer"] = "FAIL"
            return {
                "allowed": False,
                "blocked_by": "PromptRiskScorer",
                "reason": f"Blocked before AI Agent: Risk score {risk_score}/100 exceeded threshold ({self.risk_threshold}).",
                "risk_score": risk_score,
                "flags": flags,
                "checks": checks,
            }
        checks["prompt_risk_scorer"] = "PASS"

        # 2. Merchant Whitelist Policy
        if target_address.strip().lower() != self.allowed_merchant:
            checks["merchant_whitelist"] = "FAIL"
            return {
                "allowed": False,
                "blocked_by": "MerchantWhitelistGuardrail",
                "reason": "Blocked by Policy Guardrail: Recipient address is not in verified Merchant whitelist.",
                "risk_score": max(risk_score, 85),
                "flags": flags + ["Unauthorized Recipient Address"],
                "checks": checks,
            }
        checks["merchant_whitelist"] = "PASS"

        # 3. Amount Bounds Policy
        if amount_mon <= 0 or amount_mon > self.max_amount_mon:
            checks["amount_limit"] = "FAIL"
            return {
                "allowed": False,
                "blocked_by": "AmountLimitGuardrail",
                "reason": f"Blocked by Policy Guardrail: Amount {amount_mon} MON is outside (0, {self.max_amount_mon}] MON.",
                "risk_score": max(risk_score, 75),
                "flags": flags + ["Amount Limit Violated"],
                "checks": checks,
            }
        checks["amount_limit"] = "PASS"

        return {
            "allowed": True,
            "blocked_by": None,
            "reason": "Passed all Pre-Agent Guardrails & Risk Checks.",
            "risk_score": risk_score,
            "flags": flags,
            "checks": checks,
        }
