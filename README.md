# Monad-Agent-Guard

Pre-agent security console and transaction validation layer for autonomous AI agents operating on **Monad Testnet**. It scores prompt/intent risk, enforces policy guardrails before signing or broadcasting transactions, and logs every decision to an append-only audit trail.

## Architecture Overview

```
User Prompt / Agent Intent
          │
          ▼
 ┌──────────────────┐
 │  riskscorer.py   │  ──► Evaluates prompt/action risk signals
 └────────┬─────────┘
          ▼
 ┌──────────────────┐
 │   guardrail.py   │  ──► Whitelist, amount limit, regex & rate checks
 └────────┬─────────┘
          ▼
     ┌────┴────┐
   ALLOW     BLOCK
     │         │
     ▼         ▼
┌─────────┐  ┌──────────┐
│wallet.py│  │ store.py │ (Audit log: blocked/flagged)
└────┬────┘  └────┬─────┘
     ▼            │
Monad Testnet ◄───┘
```
## Project Structure 
```
monad-agent-guard/
├── src/
│   ├── __init__.py
│   ├── api.py          # FastAPI routes and health/simulation endpoints
│   ├── agent.py        # Pre-execution validation pipeline orchestration
│   ├── riskscorer.py   # Prompt & transaction risk scoring logic
│   ├── guardrail.py    # Address whitelisting, limits, regex & rate limits
│   ├── wallet.py       # Web3.py client for Monad Testnet interactions
│   └── store.py        # Audit log persistence and filtering
├── index.html          # Security console UI (pipeline view & live log filter)
├── requirements.txt    # Python dependencies
└── README.md
```
Security Controls

    Risk Scoring (riskscorer.py): Assigns risk indicators to incoming instructions and transaction parameters before execution.

    Guardrail Policy (guardrail.py): Applies regex pattern matching, destination address allowlisting, transaction value caps, and request rate limiting.

    Pre-Agent Gate (agent.py & api.py): Blocks high-risk or policy-violating actions before any wallet signing or testnet call occurs.

    Audit Logging (store.py): Records allowed, flagged, and blocked events for inspection and filtering in the web console.

## Environment Setup 
```
git clone [https://github.com/efetekeli-dev/Monad-Agent-Guard.git](https://github.com/efetekeli-dev/Monad-Agent-Guard.git)
cd Monad-Agent-Guard
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
## Configure Environment Variables
```
MONAD_RPC_URL=[https://testnet-rpc.monad.xyz](https://testnet-rpc.monad.xyz)
MONAD_CHAIN_ID=10143
BUYER_ADDRESS=0xYourTestnetBuyerAddress
MERCHANT_ADDRESS=0xYourTestnetMerchantAddress
BUYER_PRIVATE_KEY=0xYourTestnetPrivateKey
MAX_TX_LIMIT_MON=1.0
```
## Run the Server
```
uvicorn src.api:app --reload --host 0.0.0.0 --port 8000
``` 

