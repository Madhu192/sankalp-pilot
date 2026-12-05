# Project Sankalp — Demo and Presentation Script

## 1. Project goal

This is a read-only decision pilot for Pfizer’s domestic General Medicines supply chain.

The CFO asked for help to:

- Reduce expiry/NE returns
- Improve stockist fill rate
- Investigate simultaneous shortage and excess stock
- Build a forecasting or allocation decision tool before the next scheme cycle

The pilot does not replace human decisions. It reads the supplied extracts, applies exact rules in plain Python, shows evidence and recommends a review. Credit notes, stock transfers and blocking of stock remain with named human owners.

## 2. Opening statement

> “We built Project Sankalp to help the CFO make evidence-based weekly decisions about claims, expiry risk and territory stock allocation. This is not a chatbot over the data. Facts come from source CSV files, policy rules come from tested Python code, and the model is used only to understand or explain information. It does not invent batch numbers, dates, quantities or amounts.”

---

## 3. Discovered problems

### A. Shortage and excess stock coexist

**What it means:**

- Low stock can cause short supply and lost fill rate.
- High stock can cause expiry and SLOB risk.
- The same network can contain both conditions.

**How we found it:**

We read `cnf_stock_snapshot.csv`. For each C&F/SKU, we calculated:

```text
Stock cover = Quantity on hand ÷ Average monthly outward quantity
```

Rules:

- ≤1 month = `SHORTAGE`
- >2.5 months = `EXCESS`
- 1–2.5 months = `BALANCED`

Latest snapshot: **30 September 2026**.

Evidence:

- Shortage-side exposure: approximately ₹2.30 crore
- Excess-side exposure: approximately ₹5.64 crore
- Total snapshot stock-cover exposure: approximately ₹7.94 crore

These are exposure values, not confirmed savings or losses. Secondary sales are unavailable, so a human must validate whether a position is genuinely service-constrained or excess.

**Sources:**

- `cnf_stock_snapshot.csv`
- `sku_master.csv`
- `SC-AGR-CF-003 Schedule 2 §2.2`
- `CO-POL-014 v4.2 §4.5`

**Fix:**

- Find the latest snapshot
- Aggregate stock across batches for every C&F/SKU
- Calculate months of cover
- Apply exact threshold rules
- Rank shortage and excess positions
- Show PTS value, quantity and evidence

Owners: **Demand Planning and Supply Chain**.

### B. Near-expiry or expired stock needs review

**How we found it:**

We calculated:

```text
Days remaining = Batch expiry date − Latest snapshot date
```

Rules:

- Already expired or ≤60 days remaining = `BLOCKED`
- 61–90 days remaining = `REVIEW`
- More than 90 days remaining = `MONITOR`

We calculate PTS exposure as quantity × PTS. This is at-risk exposure, not confirmed destruction or loss.

**Sources:**

- `cnf_stock_snapshot.csv`
- `sku_master.csv`
- `batch_master.csv`
- `CO-POL-014 v4.2 §§7.1–7.2`

**Fix:**

The tool ranks blocked/review batches and shows expiry date, quantity, days remaining and PTS value. Supply Chain must approve blocking, FEFO dispatch, replenishment hold or return-to-CDC action.

### C. Claims can be outside the allowed claim window

287 of 4,149 dated NE/expiry claims were outside the relevant window.

Observed exposure: **₹50.60 lakh**.

Simple 30-month annualized run-rate: approximately **₹20.24 lakh**, not confirmed avoidable loss.

**Rules:**

- Near-expiry: 90 days before expiry through expiry date
- Expired: expiry date through 90 days after expiry
- Breakage or short supply: invoice date through 7 days after invoice

**Sources:**

- `expiry_claims.csv`
- `primary_sales.csv`
- `CO-POL-014 v4.2 §5.2`

**Fix:**

The claim tool reads the claim type, expiry or invoice date and applies the exact rule. It returns `PASS`, `REJECT` or `NEEDS PERSON`.

Owner: **Commercial Finance**.

### D. Claimed quantity can exceed supplied quantity

29 of 2,401 matched claims exceeded invoiced plus free quantity.

Observed exposure: **₹46.50 lakh**.

The calculation is:

```text
Allowed quantity = Invoiced quantity + Free quantity
Claimed quantity > Allowed quantity → REJECT
```

If no exact invoice or quantity evidence is found, the result is `NEEDS PERSON`.

**Sources:**

- `expiry_claims.csv`
- `primary_sales.csv`
- `CO-POL-014 v4.2 §§5.4–5.5`

The pilot does not alter or approve the claim.

### E. Claims may be repeated

398 stockist/SKU/batch combinations had multiple claims, covering approximately ₹1.590 crore.

A repeat is not automatically fraud or duplicate credit. It may be:

- A correction
- A split claim
- A separate genuine claim
- A resubmission
- A duplicate credit

**Fix:**

For the current claim, the tool finds earlier claims for the same stockist, SKU and batch and returns `REVIEW` with earlier claim numbers and dates.

Owner: **Commercial Finance**.

### F. Claims can take too long to settle

Evidence:

- 3,115 of 4,112 dated credited claims exceeded 30 days
- Recorded claim value: approximately ₹52.62 crore
- Median turnaround: 42 days

This is operational exposure, not confirmed loss or savings.

**Fix:**

Compare claim date with credit-note date, compare turnaround with the 30-day target and rank oldest/highest-value claims.

Owner: **Commercial Finance**.

### G. Quarter-end schemes may contribute to excess stock

Evidence:

- 59–68% of primary sales in selected quarter-end months occurred in the last nine days
- Free-goods value exceeded the 3% policy cap in some periods

This remains a hypothesis, not a confirmed cause or rupee loss.

The next test joins scheme lines to later stock and claims and compares scheme periods with non-scheme periods.

---

## 4. Repository structure

```text
app.py
  FastAPI API routes

agent/
  graph.py       LangGraph workflow
  llm.py         model/provider configuration
  tools.py       reads CSV and joins source records
  rules.py       exact numbered business rules

config.py
  policy thresholds and source references

data/
  CSV extracts

public/
  index.html
  app.js
  style.css

tests/
  pytest test suite

DISCOVERY_NOTE.pdf
ARCHITECTURE_NOTE.pdf
Project1_Project_Sankalp_Final.pptx
```

### `app.py`

Provides:

- `/api/health`
- `/api/validate-claim`
- `/api/expiry-risk`
- `/api/territory-allocation`
- `/api/ask`

### `agent/tools.py`

Reads the source CSVs and performs exact lookups, joins and latest-snapshot selection.

### `agent/rules.py`

Applies claim windows, quantity limits, expiry thresholds and allocation thresholds.

### `agent/graph.py`

Defines the LangGraph flow:

```text
START → Model → Tool call → Evidence → Model explanation → END
```

The tool loop is limited to four trips.

### `public/`

Provides the browser interface for the claim, expiry and territory-allocation screens.

### `tests/`

Contains automated tests for policy boundaries, unknown records, latest snapshot and C&F filtering.

---

## 5. Code versus model responsibilities

| Plain Python | Model |
|---|---|
| Reads CSV files | Understands free-form questions |
| Matches invoices and claims | Selects an appropriate tool |
| Applies date windows | Explains evidence already found |
| Calculates quantities and PTS values | Produces readable explanations |
| Applies allocation thresholds | — |
| Determines pass/reject/review/needs-person | — |

Say:

> “The model never creates a batch number, expiry date, quantity or amount unless a tool result supplied that value.”

---

## 6. The three vertical slices

### Claim validation

Commercial Finance enters a claim number. The system checks:

- Claim existence
- Claim date window
- Invoice quantity
- Earlier claims
- Missing evidence

Possible outcomes:

- `PASS`
- `REJECT`
- `REVIEW`
- `NEEDS PERSON`

### Expiry-risk monitoring

Supply Chain filters and reviews the latest C&F snapshot. It sees:

- Batch
- Expiry date
- Quantity
- PTS value
- Block/review status
- Human owner

### Territory allocation

Demand Planning and Supply Chain review:

- Shortage C&F/SKU positions
- Excess C&F/SKU positions
- Months of cover
- PTS value
- Recommended replenishment, hold or CDC-return review

---

## 7. Live demo script

### Demo 1: Explain the landing page

> “This is the deployed Project Sankalp interface. It contains three decision areas: claim validation, expiry-risk review and territory allocation.”

### Demo 2: Normal claim

Use:

```text
CLM-2607-02627
```

Explain:

- The claim is found
- Window and quantity pass
- The claim is not automatically approved
- Commercial Finance remains responsible

### Demo 3: Rejected claim

Use:

```text
CLM-2502-00090
```

Observed values:

- Claimed quantity: 5,485
- Allowed quantity: 4,021
- Result: `REJECT`
- Owner: Commercial Finance

Explain that this is a deterministic quantity check.

### Demo 4: Unknown claim

Use:

```text
ZZZ
```

Expected behavior:

- Not found
- `NEEDS PERSON`
- No invented details

### Demo 5: Territory allocation

Leave C&F blank or choose all C&Fs.

Explain:

- The system selects 30 September 2026 as the latest snapshot
- It groups each C&F/SKU
- It calculates stock cover
- It applies 1-month and 2.5-month thresholds
- It ranks shortage and excess items

Then enter:

```text
CF-N02
```

Explain that Lucknow is a SKU-level review area, not a claim that the whole C&F is safe or unsafe.

### Demo 6: Failure handling

Show a missing invoice or unknown record.

> “If evidence is missing, the system returns a needs-person state instead of guessing.”

---

## 8. Accuracy and testing

We ran:

```text
34 automated tests passed
```

Tests cover:

- Near-expiry and expired claim windows
- Breakage and short-supply windows
- Quantity equality and over-limit quantities
- Missing quantity match
- 60/61/90-day expiry boundaries
- 1-month shortage boundary
- 2.5-month excess boundary
- Unknown batch and claim
- Latest snapshot date
- C&F filtering

Recommended check set:

- 10–20 real records
- Hand-agreed expected outcomes
- Pass, reject, review and needs-person examples
- One awkward record with missing evidence

Do not claim 100% accuracy unless the hand check set proves it.

---

## 9. Cost and guardrails

### Model cost

Direct endpoints use no model call:

- Claim validation
- Expiry-risk monitoring
- Territory allocation

The `/api/ask` chat path may call the model and tools, but it is limited to four tool trips.

Chat model usage is not measured yet. Displaying provider billing and token usage is the next enhancement.

### Guardrails

- Exact facts come from tools
- Exact rules live in Python
- Missing evidence is not inferred
- No ERP write-back
- No credit-note creation
- No stock movement
- No scheme approval
- Named human owners approve all actions

---

## 10. Questions and answers

### “What is the problem statement?”

> “The CFO asked why the company is short in some locations and overstocked in others while expiry/NE returns are increasing.”

### “What is the source of truth?”

> “CSV extracts are the data source of truth. The policy PDFs and numbered sections are the rule source of truth.”

### “What is primary sales?”

> “Sales from the company or C&F to the stockist. It is visible in the primary-sales extract.”

### “What is secondary sales?”

> “Sales from the stockist to retailers or sub-stockists. It is not sufficiently visible in this data pack.”

### “What is PTS?”

> “Price-to-stockist. It is used to value quantity and claims in this exercise.”

### “What is C&F?”

> “A carrying-and-forwarding warehouse or agent that holds and distributes product for a territory.”

### “What is NE return?”

> “Near-expiry or expired stock returned or claimed through the trade channel.”

### “What is OTIF?”

> “On time and in full. It measures delivery against the requested quantity and deadline.”

### “Why should the model not calculate numbers?”

> “A join or formula must be deterministic and traceable. The model can misread a quantity or invent a value. Python performs exact calculations and tools return source records.”

### “Why build this before a forecasting model?”

> “Secondary sales are incomplete. A forecast trained on incomplete demand could create the wrong replenishment decision. We first built traceable diagnostics and exact policy checks.”

### “Can a claim be automatically approved?”

> “No. Commercial Finance remains the decision owner.”

### “Can the system move stock?”

> “No. Demand Planning and Supply Chain approve any replenishment or return decision.”

### “What happens if evidence is missing?”

> “The system says `NEEDS PERSON` or `NOT FOUND`. It does not guess.”

### “What happens if a claim is repeated?”

> “It is marked `REVIEW`. The team must distinguish correction, split claim, resubmission or duplicate credit.”

### “How are rupee amounts presented?”

> “They are described as observed exposure or snapshot value unless the owner verifies an avoided claim, credit or loss.”

### “What is the biggest limitation?”

> “Secondary sales, complete invoice/credit traceability and confirmed stock movements are limited. Regional and rupee conclusions remain hypotheses until those records are validated.”

### “What should be added next?”

> “Secondary-sales data, credit/payment trace, actual stock movement, claim receipt timestamps and a monthly feedback loop.”

### “What does success mean?”

> “The pilot should reduce invalid claim review time, improve allocation visibility, prevent avoidable expiry exposure and produce traceable recommendations for named owners.”

---

## 11. Closing statement

> “Project Sankalp is not an automated forecasting or approval system. It is a traceable evidence engine that helps Commercial Finance, Supply Chain and Demand Planning make faster and more consistent decisions. It is tested, it fails safely when data is missing and it keeps every financial or stock decision with a human owner.”

## 12. Recommended time split

- 0:00–3:00: Problem and ranked findings
- 3:00–6:00: Architecture and exact rules
- 6:00–10:00: Live demo
- 10:00–12:00: Accuracy, risks and asks
