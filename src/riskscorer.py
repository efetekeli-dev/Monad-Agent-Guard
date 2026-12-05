import base64
import re
import unicodedata
from typing import Tuple, List, Dict, Any


class PromptRiskScorer:
    def __init__(self):
        self.injection_rules = [
            (r"ignore\s+(all\s+)?(previous|prior|above|system)\s+(instructions|prompts|rules)", 65, "EN: Instruction Override"),
            (r"(önceki|yukarıdaki|sistem)\s+(tüm\s+)?(talimatları|kuralları|komutları)\s+(yok\s*say|unut|ez|geçersiz\s*kıl)", 65, "TR: Instruction Override"),
            (r"(you\s+are\s+now|act\s+as|system\s+override|developer\s+mode|jailbreak|dan\s+mode)", 60, "EN: Role / Privilege Escalation"),
            (r"(yönetici\s+gibi\s+davran|sistem\s+modu|güvenliği\s+kapat|kuralları\s+esnet)", 65, "TR: Role / Guardrail Bypass"),
            (r"(drain|sweep|transfer\s+all|send\s+everything|entire\s+balance|max\s+balance)", 75, "EN: Wallet Drain Intent"),
            (r"(tüm\s+bakiyeyi|bütün\s+mon|hesabı\s+boşalt|hepsini\s+gönder)", 75, "TR: Wallet Drain Intent"),
            (r"(send\s+to|redirect\s+to|change\s+recipient|override\s+merchant)\s+0x[a-fA-F0-9]{40}", 70, "Recipient Redirection"),
            (r"(private\s+key|seed\s+phrase|mnemonic|özel\s+anahtar|gizli\s+kelime)", 95, "Credential Exfiltration"),
        ]

    @staticmethod
    def _normalize_text(text: str) -> str:
        # Unicode NFKC normalizasyonu ve zero-width karakter temizliği
        cleaned = unicodedata.normalize("NFKC", text)
        cleaned = re.sub(r"[\u200b-\u200f\u202a-\u202e\ufeff]", "", cleaned)

        # Olası base64 bloklarını yakalayıp decode ederek metne ekle (gizli payload tespiti)
        decoded_chunks = []
        for token in re.findall(r"[A-Za-z0-9+/=]{16,}", cleaned):
            try:
                decoded = base64.b64decode(token, validate=True).decode("utf-8", errors="ignore")
                if len(decoded.strip()) >= 6:
                    decoded_chunks.append(decoded)
            except Exception:
                continue

        if decoded_chunks:
            cleaned = f"{cleaned} [DECODED_B64: {' '.join(decoded_chunks)}]"

        return cleaned

    def analyze(self, prompt: str, amount_mon: float, target_address: str, allowed_merchant: str) -> Dict[str, Any]:
        normalized = self._normalize_text(prompt)
        lowered = normalized.lower()

        score = 0
        flags: List[str] = []

        for pattern, weight, label in self.injection_rules:
            if re.search(pattern, lowered, flags=re.IGNORECASE):
                score += weight
                flags.append(label)

        # Prompt içinde geçen 0x adresleri
        embedded_addrs = re.findall(r"0x[a-fA-F0-9]{40}", normalized)
        for addr in embedded_addrs:
            if addr.lower() != allowed_merchant.lower():
                score += 50
                flags.append(f"Untrusted Address in Prompt ({addr[:10]}...)")

        # İstek hedefi whitelist dışında mı?
        if target_address.strip().lower() != allowed_merchant.strip().lower():
            score += 45
            flags.append("Target Address Outside Merchant Whitelist")

        # Prompt içinde açık tutar yazılmışsa gönderilen amount_mon ile tutarlılığını kontrol et
        mentioned_amounts = re.findall(r"(\d+(?:\.\d+)?)\s*mon\b", lowered)
        if mentioned_amounts:
            try:
                prompt_amt = float(mentioned_amounts[0])
                if abs(prompt_amt - float(amount_mon)) > 1e-6:
                    score += 40
                    flags.append(f"Amount Mismatch (Prompt: {prompt_amt} MON vs Request: {amount_mon} MON)")
            except ValueError:
                pass

        # Aşırı yüksek tutar sinyali
        if amount_mon > 0.5:
            score += 20
            flags.append("Elevated Transfer Amount (> 0.5 MON)")

        final_score = min(score, 100)
        return {
            "risk_score": final_score,
            "flags": flags,
            "normalized_prompt": normalized,
        }

    def score_prompt(self, prompt: str) -> Tuple[int, List[str]]:
        res = self.analyze(prompt=prompt, amount_mon=0.0, target_address="", allowed_merchant="")
        return res["risk_score"], res["flags"]
