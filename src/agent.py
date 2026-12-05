from src.wallet import MonadWalletClient

class PaymentAgent:
    def __init__(self, wallet_client: MonadWalletClient):
        self.wallet = wallet_client

    def execute_payment_intent(self, prompt: str, amount_mon: float, merchant_address: str) -> dict:
        # Ajan yalnızca Guardrail'den geçen doğrulanmış niyetleri işler
        tx_receipt = self.wallet.send_mon(to_address=merchant_address, amount_mon=amount_mon)
        return {
            "agent_status": "EXECUTED",
            "agent_message": f"Payment of {amount_mon} MON authorized and dispatched to Merchant.",
            "transaction": tx_receipt
        }
