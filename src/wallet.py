import os
import hashlib
import time
from web3 import Web3
from dotenv import load_dotenv

load_dotenv()


class MonadWalletClient:
    def __init__(self):
        self.rpc_url = os.getenv("MONAD_RPC_URL", "https://testnet-rpc.monad.xyz").strip()
        self.chain_id = int(os.getenv("MONAD_CHAIN_ID", "10143").strip())
        raw_key = os.getenv("BUYER_PRIVATE_KEY", "").strip()
        self.private_key = self._normalize_private_key(raw_key)
        self.configured_buyer_address = (
            os.getenv("BUYER_ADRESS")
            or os.getenv("BUYER_ADDRESS")
            or ""
        ).strip()
        self.merchant_address = os.getenv(
            "MERCHANT_ADDRESS",
            "0x3d9A95DF5E45CA3B1D943b442a0E85134B233AEC"
        ).strip()
        self.w3 = Web3(Web3.HTTPProvider(self.rpc_url))

    @staticmethod
    def _normalize_private_key(raw_key: str) -> str:
        if not raw_key:
            return ""
        clean = raw_key[2:] if raw_key.lower().startswith("0x") else raw_key
        if len(clean) == 64:
            return "0x" + clean
        return ""

    def has_valid_private_key(self) -> bool:
        return bool(self.private_key and len(self.private_key) == 66)

    def get_buyer_address(self) -> str:
        if self.has_valid_private_key():
            return self.w3.eth.account.from_key(self.private_key).address
        if self.configured_buyer_address:
            return self.configured_buyer_address
        return "0x3A8606599429B9c2379e615166ABAd68883FB631"

    def get_balance_mon(self, address: str) -> str:
        try:
            if self.w3.is_connected() and Web3.is_address(address):
                wei_bal = self.w3.eth.get_balance(Web3.to_checksum_address(address))
                mon_bal = float(self.w3.from_wei(wei_bal, "ether"))
                return f"{mon_bal:.4f}"
        except Exception:
            pass
        return "N/A"

    def send_mon(self, to_address: str, amount_mon: float) -> dict:
        buyer_addr = self.get_buyer_address()

        if self.has_valid_private_key() and self.w3.is_connected():
            try:
                checksum_buyer = Web3.to_checksum_address(buyer_addr)
                checksum_to = Web3.to_checksum_address(to_address)
                nonce = self.w3.eth.get_transaction_count(checksum_buyer)
                tx = {
                    "nonce": nonce,
                    "to": checksum_to,
                    "value": self.w3.to_wei(amount_mon, "ether"),
                    "gas": 21000,
                    "gasPrice": self.w3.eth.gas_price,
                    "chainId": self.chain_id,
                }
                signed_tx = self.w3.eth.account.sign_transaction(tx, self.private_key)
                tx_hash = self.w3.eth.send_raw_transaction(signed_tx.raw_transaction)
                tx_hex = self.w3.to_hex(tx_hash)
                return {
                    "mode": "LIVE_MONAD_TESTNET",
                    "from": checksum_buyer,
                    "to": checksum_to,
                    "amount_mon": amount_mon,
                    "tx_hash": tx_hex,
                    "explorer": f"https://testnet.monadexplorer.com/tx/{tx_hex}",
                }
            except Exception as e:
                return {"error": str(e), "mode": "LIVE_FAILED"}

        pseudo_hash = "0x" + hashlib.sha256(
            f"{buyer_addr}{to_address}{amount_mon}{time.time()}".encode()
        ).hexdigest()
        return {
            "mode": "SIMULATED_MONAD_TX",
            "from": buyer_addr,
            "to": to_address,
            "amount_mon": amount_mon,
            "tx_hash": pseudo_hash,
            "explorer": f"https://testnet.monadexplorer.com/tx/{pseudo_hash}",
        }
