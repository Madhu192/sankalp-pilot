# Architecture Note

**System:** Project Sankalp read-only pilot

**Workflow constraint:** LangGraph graph with FastAPI, plain HTML/CSS/JavaScript, static CSV extracts and named human decision owners

**Baseline verification:** `34 passed` via `pytest -q`; allocation thresholds have boundary tests at 1.0 month and 2.5 months.

## 1. End-to-end architecture

```mermaid
flowchart LR
    U[Human user] --> F[public/ frontend]
    F -->|POST API| A[FastAPI app.py]
    A -->|free-form question| G[LangGraph graph]
    A -->|direct vertical-slice call| T[Tool functions]
    G --> M[Model call]
    M -->|tool call| T
    T --> D[(CSV extracts in data/)]
    T --> R[Plain-Python rules in rules.py]
    R --> T
    T --> O[Evidence + recommendation]
    O --> F
    O --> H[Commercial Finance / Supply Chain / Demand Planning]
    H -->|approve or change| X[No system write-back]
```

### Core flow

1. The browser sends a claim number, C&F code or natural-language question to FastAPI.
2. Direct endpoints call exact tool functions. The question endpoint enters the LangGraph model/tool loop.
3. Tools load and filter CSVs. Rules apply numbered policy thresholds.
4. The response contains outcome, evidence rows/files, policy clause and human owner.
5. A person decides. The pilot does not create credit notes, block stock, transfer stock or approve schemes.

## 2. Code and model responsibilities

| Responsibility | Owner | Reason |
|---|---|---|
| Read CSV data, normalize values and return source evidence | Plain Python tools | Facts must be traceable and repeatable. |
| Join claim, invoice, stock, batch and SKU records | Plain Python tools | A formula/join must not be delegated to an LLM. |
| Apply claim windows, quantity limit and allocation thresholds | `agent/rules.py` | Exact numbers are testable and cited from policy/config. |
| Detect missing/ambiguous evidence | Plain Python tools/rules | Missing evidence becomes `NEEDS PERSON`, never inference. |
| Extract or classify free-form input | Model, if needed | Valid for label/field extraction only; not exact fact calculation. |
| Select an appropriate tool for `/api/ask` | LangGraph model node | The graph is bounded to four tool trips. |
| Explain evidence already returned by tools | Model | The explanation must reference tool evidence and cannot introduce quantities, dates or values. |
| Approve claim, transfer stock or write off expiry | Named human owner | Financial and physical actions remain outside system write-back. |

## 3. Tools and data sources

| Tool | Data/source read | Output | Human owner |
|---|---|---|---|
| `lookup_batch` / `batch_record` | `batch_master.csv` + `sku_master.csv` | Batch, SKU, dates and PTS/MRP evidence or `found=false` | None / general query |
| `validate_claim` / `lookup_claim` | `expiry_claims.csv`, `primary_sales.csv`, `CO-POL-014` | Window, quantity, earlier-claim and final claim outcome | Commercial Finance |
| `expiry_risk` / `monitor_expiry` | Latest `cnf_stock_snapshot.csv` + `sku_master.csv` + policy §§7.1–7.2 | Ranked BLOCKED/REVIEW batches, expiry, quantity and PTS value | Supply Chain |
| `territory_allocation` / `monitor_allocation` | Latest `cnf_stock_snapshot.csv` + `sku_master.csv` + replenishment policy | C&F/SKU shortage/excess ranking and stock-cover months | Demand Planning + Supply Chain |

The latest stock snapshot is selected by maximum valid `snapshot_date`, currently **30 Sep 2026**, rather than assumed by file position or model judgment.

## 4. Graph and state

The natural-language graph has two nodes:

- `model`: receives system instructions and user message; can bind and call tools.
- `tools`: executes the named tool and returns `ToolMessage` evidence.

State contains the message history and trip count. `MAX_TRIPS = 4` prevents an unbounded tool loop. When no tool call remains, the graph ends. Direct vertical-slice endpoints bypass unnecessary model calls and therefore avoid model cost and hallucination risk.

## 5. Failure handling

| Failure | System behavior |
|---|---|
| Unknown batch or claim | `found=false`, explicit reason and `NEEDS PERSON` where validation is required. |
| Missing invoice or quantity | `NEEDS PERSON`; no pass/fail guess. |
| Missing/unknown expiry or claim date | `NEEDS PERSON` with policy rule reference. |
| Unknown claim type | `NEEDS PERSON`; unknown is never accepted. |
| Missing stock snapshot date | `found=false` / `NEEDS PERSON`; no stale snapshot is selected. |
| Zero monthly outward movement | No-stock or needs-person classification rather than division by zero. |
| Missing model API key | HTTP 503 with setup message. |
| Empty claim number | HTTP 400 with required-field message. |
| Model/provider error | Explainable API error; no silent numeric substitution. |

CSV dictionaries are loaded once with `lru_cache`. Policy numbers live in `config.py`, with page/section references beside their values.

## 6. Estimated cost per run

| Run type | Model calls | Estimated cost basis |
|---|---:|---|
| Claim validation endpoint | 0 | No model or tool-LLM charge; only compute/hosting. |
| Expiry-risk endpoint | 0 | No model or tool-LLM charge; only compute/hosting. |
| Allocation endpoint | 0 | No model or tool-LLM charge; only compute/hosting. |
| `/api/ask`, single lookup and one explanation | 1–2 | Planning estimate: about ₹0.01–₹0.15 per run, depending on tokens and OpenRouter/model pricing. |
| `/api/ask`, maximum loop | Up to 4 | Planning ceiling: about ₹0.30–₹0.60 per run; normally lower. |

These are planning estimates, not provider quotations. The live model is `openai/gpt-4o-mini`, supplied through OpenRouter. The final architecture note should replace estimates with observed token usage and provider billing after deployment; direct endpoints are the low-cost recommendation for all production-style vertical-slice actions.

## 7. Accuracy and acceptance checks

- `pytest -q`: **34 tests passed**.
- Rule tests include near-expiry, expired, breakage, quantity, expiry-day boundaries and 1-month/2.5-month allocation boundaries.
- Tool tests verify unknown data, latest snapshot date, C&F filtering and named human owners.
- API tests verify health and endpoint behavior.
- Recommended check set: 10–20 real records, agreed by hand, recorded as pass/reject/review/needs-person and executed after every change.
