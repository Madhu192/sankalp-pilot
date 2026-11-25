# Instructions for the coding agent

Read this file before every task. Keep it short and keep it true.

## What we are building
A weekly Project Sankalp tool for the domestic supply chain: claim validation, expiry-risk monitoring, and territory allocation decisions. Pfizer-like but fictional; human owners approve all recommendations.

## Architecture
```
Browser -> public/ -> FastAPI app.py
app.py -> agent/graph.py -> LangGraph nodes -> agent/tools.py
agent/tools.py -> plain CSV reads in data/
agent/rules.py -> exact claim and expiry rules
Model -> classify/explain only; tools -> exact facts
```

## Rules
- Facts come from tools that read `data/`. The model never writes a batch number, date, quantity or amount that did not come from a tool result.
- Business rules (claim windows, quantity limits, thresholds) live in plain Python in `agent/rules.py`, each with a pytest test.
- One small change per task. Run `pytest -q` after each change.
- Do not add a database, vector store, framework or new folder.
- The frontend stays in `public/` as plain HTML, CSS and JavaScript.
- Secrets live only in `.env` locally and Vercel environment variables.

## Current task
Building the third vertical slice: rank C&F/SKU shortage and excess positions from the latest stock snapshot. Done means 1-month shortage and 2.5-month excess policy tests pass, latest snapshot is evidenced, and Demand Planning plus Supply Chain remain the human action owners.
