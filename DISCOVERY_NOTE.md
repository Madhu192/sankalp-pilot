# Discovery Note

**Project:** Project Sankalp — domestic supply-chain decision pilot

**Evidence period:** 1 Apr 2024–30 Sep 2026, unless stated otherwise

**Document status:** Draft for review; rupee figures are exposure or observed value, not automatically recoverable profit or loss.

## 1. CFO objective and ranked problems

The CFO requires an evidence-based forecasting and allocation tool to reduce expiry/NE returns and improve stockist fill rate. The named human owners must approve every financial or stock action.

| Rank | Problem / evidence | Rupee exposure and method | Primary owner | Decision requested |
|---|---|---|---|---|
| 1 | **Trade stock is simultaneously short and excess.** At the latest snapshot, 30 Sep 2026, the allocation proxy identified ₹2.300 crore of shortage-side stock value and ₹5.639 crore of excess-side stock value. Lucknow showed ₹0.435 crore visible stock and Kolkata ₹3.660 crore, despite SKU-level service differences. | Snapshot value is visible stock at PTS, not annual savings. `cnf_stock_snapshot.csv`; SKU prices from `sku_master.csv`. Shortage and excess are quantified by a ≤1-month and >2.5-month cover rule. | Demand Planning + Supply Chain | Replenishment review for shortage; hold/return review for excess. |
| 2 | **Near-expiry stock is rejected or requires review at C&F.** The evidence set has batch positions expiring within 60 days (block) or 61–90 days (review). | Use PTS × quantity to rank exposure; not all value is confirmed loss. `cnf_stock_snapshot.csv`, `sku_master.csv`, policy `CO-POL-014 v4.2 §§7.1–7.2`. | Supply Chain | Confirm FEFO blocking, return-to-CDC, and replenishment hold actions. |
| 3 | **Claim eligibility and quantity may be incorrect.** 287 of 4,149 dated NE/expiry claims were outside the claim window, exposing ₹50.60 lakh. Separately, 29 of 2,401 matched claims exceeded invoiced-plus-free quantity, exposing ₹46.50 lakh. | Observed exposure over 30 months; simple 12-month run-rate estimates are ₹20.24 lakh and ₹18.60 lakh respectively. `expiry_claims.csv`, `primary_sales.csv`, `batch_master.csv`. | Commercial Finance | Reject or route outside-window and over-limit claims; no automatic credit. |
| 4 | **Claims may be resubmitted or repeated.** 398 stockist/SKU/batch combinations had more than one claim, covering ₹1.590 crore. 202 repeated rows occurred across 100 exact stockist/SKU/batch/quantity/type keys. | ₹1.590 crore is period exposure, not confirmed duplicate credit. `expiry_claims.csv` and credit-note dates/values. | Commercial Finance | Deduplicate and verify credit-note/payment trace. |
| 5 | **Claim settlement backlog is not a lost-sale metric but is operational exposure.** 3,115 of 4,112 dated credited claims took more than 30 days to settle, covering ₹52.62 crore; median turnaround was 42 days. | ₹52.62 crore is credited claim value in the extract period, not savings. `expiry_claims.csv`; target `CO-POL-014 v4.2 §5.6`. | Commercial Finance | Prioritize oldest/high-value queue and record process bottlenecks. |

Additional evidence: quarter-end primary-sales concentration and free-goods activity remain hypotheses requiring claim/stock linkage; they should not be presented as settled loss until causal evidence is complete.

## 2. Identified problems and proposed fixes

| Actual problem identified | Root-cause signal | How the pilot fixes it | Human owner / next action |
|---|---|---|---|
| C&F locations contain both stock shortages and excess at the same time. | The allocation proxy found ≤1-month cover in some C&F/SKU positions while other positions exceeded 2.5 months. Lucknow and Kolkata provide a regional example, but secondary sales are unavailable. | Rank C&F/SKU combinations from the latest snapshot using monthly outward movement. `≤1` month is `SHORTAGE`; `>2.5` months is `EXCESS`; 1–2.5 months is `BALANCED`. Return PTS value, pack quantity and stock-cover evidence. | Demand Planning and Supply Chain validate demand and approve replenishment holds or replenishment requests. |
| Near-expiry or expired C&F batches may remain available for dispatch. | Batch expiry, quantity and rolling outward movement are not consistently converted into one ranked action list. | Match the latest snapshot to SKU PTS and batch expiry. Block stock within 60 days or already expired; require review for 61–90 days; rank by PTS exposure. | Supply Chain confirms FEFO, blocking, return-to-CDC or replenishment actions. |
| Claim dates can be outside the approved window. | 287 of 4,149 dated NE/expiry claims were outside the policy window. | Calculate exact claim windows in plain Python: near-expiry starts 90 days before expiry; expired claims end 90 days after expiry; breakage/short-supply claims end 7 days after invoice. | Commercial Finance rejects or reviews the claim; the pilot never posts a credit note. |
| Claimed quantities can exceed supplied quantity. | 29 of 2,401 matched claims exceeded invoiced-plus-free quantity, creating ₹46.50 lakh observed exposure. | Join claim to invoice, stockist, SKU and batch; sum invoiced plus free quantity; reject only when claimed quantity is above that allowance. No exact invoice match becomes `NEEDS PERSON`. | Commercial Finance resolves unmatched invoices and approves or rejects the claim. |
| The same stockist/SKU/batch can receive repeated claims. | 398 combinations had multiple claims; 202 exact repeated rows were found across 100 keys. | Trace earlier claims up to the claim date for the same stockist, SKU and batch. Mark repeats as `REVIEW` and show earlier claim numbers and dates. | Commercial Finance traces credit notes and distinguishes correction, split claim or duplicate credit. |
| Credited claims can take too long to settle. | 3,115 credited claims took more than 30 days; the median turnaround was 42 days. | Add claim-age and oldest/highest-value queue views using claim and credit-note dates. Compare settlement age with the 30-day policy target. | Commercial Finance prioritizes backlog resolution and fixes process bottlenecks. |

**Fix principle:** keep exact facts and policy thresholds in plain Python and CSV tools. Use the model only for classification or explanation of evidence already returned by tools. The pilot will never move stock or issue a credit note.

## 3. Source trace and exact policy basis

- `cnf_stock_snapshot.csv`: latest month-end snapshot at **30 Sep 2026**; C&F, batch, expiry, quantity and rolling three-month outward movement.
- `primary_sales.csv`: invoice, stockist, SKU, batch, invoiced/free quantity and PTS/net value.
- `expiry_claims.csv`: claim date, stockist, C&F, SKU, batch, quantity, value, status and credit-note dates.
- `sku_master.csv`: PTS, MRP and shelf life.
- `batch_master.csv`: batch expiry and manufacturing data.
- `CO-POL-014 v4.2`: claim windows (§5.2), missing-invoice evidence (§5.4), quantity ceiling (§5.5), credit-note target (§5.6), RSL (§7.1) and blocked stock (§7.2).
- `SC-AGR-CF-003 Schedule 2 §2.2`: C&F replenishment cover basis.

The pilot must preserve row/file traceability and policy references on screen. It must not convert exposure into "savings" until the evidence and named owner confirm an action and financial outcome.

## 4. Selected users and scope

- **Commercial Finance:** validates claims, duplicate/repeat status and credit-note follow-up.
- **Supply Chain:** reviews blocked/review expiry stock and replenishment constraints.
- **Demand Planning:** decides SKU/C&F allocation recommendations.
- **CFO / SteerCo:** reviews rupee exposure and policy exceptions; no direct approval is delegated to the pilot.

**Selected vertical slices:** (1) claim validation; (2) expiry-risk ranking; (3) C&F/SKU shortage/excess ranking. Each is read-only and returns `PASS`, `REJECT`, `REVIEW`, `NEEDS PERSON`, or `NO STOCK` where applicable.

## 5. Evidence inventory

| Evidence | Source / extract | What it proves | Limitation |
|---|---|---|---|
| Claim register | `expiry_claims.csv` | Claim dates, types, quantities, recorded values, status and credit notes | Registration vs. receipt date may differ; credit trace may be incomplete. |
| Primary-sales ledger | `primary_sales.csv` | Original invoice, stockist, SKU, batch, invoiced/free quantity and PTS value | Ordered quantity may be split across batch rows; unmatched invoice references remain unverified. |
| Batch master | `batch_master.csv` | Batch SKU, manufacture date and month-end expiry | Records cover batches manufactured from Oct 2023; earlier batches were archived. |
| SKU master | `sku_master.csv` | PTS/MRP, shelf life and therapy area | Prices are the SAP price master current at extraction. |
| Stock snapshot | `cnf_stock_snapshot.csv` | Latest C&F/SKU/batch stock, expiry, quantity and rolling monthly outward movement | Monthly stock position, not actual secondary sales or stockist-level demand. |
| Stockist master | `stockist_master.csv` | Stockist/C&F relationship, location and licence reference | Appointed dates are incomplete for stockists active before Apr 2024. |
| Returns policy | `CO-POL-014 v4.2`, §§5.2, 5.4, 5.5, 5.6, 7.1, 7.2 | Claim windows, invoice evidence, quantity limit, settlement target and expiry/FEFO rules | The supplied pack is fictional; the live policy version must be confirmed. |
| C&F service agreement | `SC-AGR-CF-003`, Schedule 2 §2.2 | C&F replenishment and stock-cover basis | Does not replace SKU/C&F demand validation. |
| Stakeholder interviews | `04_stakeholder_interview_notes.pdf` | Owners, current allocation concerns, claim process and management expectations | Interview statements require corroboration in records or system extracts. |
| Voice evidence | Six voice notes in the learner pack | Field/C&F observations in Indian languages | Audio must be transcribed, translated and linked to a source ID before use. |
| Channel overview | `01_company_and_channel_overview.pdf`, §§2–5 | C&F/stockist distribution model and data-system definitions | The company and channel figures are fictional teaching material. |

**Evidence principle:** every number shown to the user must carry a file and row evidence reference or an exact policy clause. Missing evidence produces `NEEDS PERSON`; it never produces a guessed batch, date, quantity, amount or approval.
