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
