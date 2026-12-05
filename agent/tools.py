"""Tools read the data pack. Exact facts come from here, never from the model.

The data files live in data/. Paths are built from this file's location so they work
the same on your laptop and on Vercel.
"""
import csv
from functools import lru_cache
from pathlib import Path

from langchain_core.tools import tool

DATA = Path(__file__).resolve().parent.parent / "data"


@lru_cache(maxsize=1)
def _batches() -> dict:
    """Batch master joined to the SKU master. Codes are cleaned so lookups do not miss."""
    with open(DATA / "sku_master.csv", newline="") as f:
        skus = {r["sku_code"].strip().upper(): r for r in csv.DictReader(f)}
    with open(DATA / "batch_master.csv", newline="") as f:
        out = {}
        for r in csv.DictReader(f):
            code = r["sku_code"].strip().upper()
            out[r["batch_no"].strip().upper()] = {**skus.get(code, {}), **r, "sku_code": code}
        return out


def batch_record(batch_no: str) -> dict:
    """Plain function: easy to test without a model."""
    row = _batches().get(batch_no.strip().upper())
    if row is None:
        return {"found": False, "batch_no": batch_no, "reason": "No such batch in the batch master"}
    return {"found": True, **row}


@tool
def lookup_batch(batch_no: str) -> dict:
    """Look up one batch in the batch master. Returns the SKU, product, manufacturing date,
    expiry date and price to stockist, or found=False if the batch does not exist.
    Use it whenever a question mentions a batch number."""
    return batch_record(batch_no)


@lru_cache(maxsize=1)
def _claims() -> list[dict]:
    with open(DATA / "expiry_claims.csv", newline="") as f:
        return [dict(r) for r in csv.DictReader(f)]


@lru_cache(maxsize=1)
def _primary_sales() -> list[dict]:
    with open(DATA / "primary_sales.csv", newline="") as f:
        return [dict(r) for r in csv.DictReader(f)]


def _clean_int(value: str) -> int:
    text = str(value or "").replace(",", "").strip()
    if not text:
        return 0
    try:
        return int(text)
    except ValueError:
        try:
            return int(float(text))
        except ValueError:
            return 0


def _date(value: str):
    from agent.rules import parse_date
    return parse_date(value)


def validate_claim(claim_no: str) -> dict:
    """Validate one real claim against dates, invoice quantity and earlier claims."""
    from agent.rules import claim_window_status, quantity_limit_status

    code = str(claim_no).strip().upper()
    claim = next((r for r in _claims() if r["claim_no"].strip().upper() == code), None)
    if claim is None:
        return {
            "found": False,
            "outcome": "NEEDS_PERSON",
            "claim_no": claim_no,
            "reason": "No such claim in expiry_claims.csv",
            "evidence": [],
        }

    claim_date = _date(claim["claim_date"])
    expiry_date = _date(claim["expiry_date_as_claimed"])
    invoice_rows = []
    allowed_qty = None
    invoice_date = None

    invoice_ref = (claim["original_invoice_ref"] or "").strip()
    if invoice_ref:
        for row in _primary_sales():
            if (row["invoice_no"].strip() == invoice_ref
                    and row["stockist_code"].strip().upper() == claim["stockist_code"].strip().upper()
                    and row["sku_code"].strip().upper() == claim["sku_code"].strip().upper()
                    and row["batch_no"].strip().upper() == claim["batch_no"].strip().upper()):
                invoice_rows.append(row)
        if invoice_rows:
            allowed_qty = sum(_clean_int(r["invoiced_qty"]) + _clean_int(r["free_qty"]) for r in invoice_rows)
            invoice_date = _date(invoice_rows[0]["invoice_date"])

    window = claim_window_status(
        claim["claim_type"],
        claim_date,
        expiry_date,
        invoice_date,
    )
    quantity = quantity_limit_status(_clean_int(claim["qty_claimed"]), allowed_qty)

    earlier = []
    if claim_date is not None:
        for r in _claims():
            r_date = _date(r["claim_date"])
            if (r["claim_no"].strip().upper() != code
                    and r_date is not None and r_date <= claim_date
                    and r["stockist_code"].strip().upper() == claim["stockist_code"].strip().upper()
                    and r["sku_code"].strip().upper() == claim["sku_code"].strip().upper()
                    and r["batch_no"].strip().upper() == claim["batch_no"].strip().upper()):
                earlier.append(r)

    statuses = [window["status"], quantity["status"]]
    if "REJECT" in statuses:
        outcome = "REJECT"
    elif "NEEDS_PERSON" in statuses:
        outcome = "NEEDS_PERSON"
    elif earlier:
        outcome = "REVIEW"
    else:
        outcome = "PASS"

    evidence = [{"source": "expiry_claims.csv", "claim_no": code, "row": claim}]
    if invoice_rows:
        evidence.append({"source": "primary_sales.csv", "rows": invoice_rows})
    else:
        evidence.append({
            "source": "CO-POL-014 v4.2 §5.4",
            "note": "No exact invoice match was found; policy allows ledger verification only with Area Manager approval.",
        })

    return {
        "found": True,
        "outcome": outcome,
        "claim_no": code,
        "claim_type": claim["claim_type"],
        "claim_value_inr": claim["claim_value_inr"],
        "status_in_register": claim["status"],
        "window_check": window,
        "quantity_check": quantity,
        "earlier_claim_count": len(earlier),
        "earlier_claims": [{"claim_no": r["claim_no"], "claim_date": r["claim_date"]} for r in earlier[:10]],
        "allowed_quantity": allowed_qty,
        "claimed_quantity": _clean_int(claim["qty_claimed"]),
        "evidence": evidence,
        "human_action_owner": "Commercial Finance",
    }


@tool
def lookup_claim(claim_no: str) -> dict:
    """Validate a claim number against expiry_claims.csv, primary_sales.csv and numbered policy rules."""
    return validate_claim(claim_no)


@lru_cache(maxsize=1)
def _stock_snapshot() -> list[dict]:
    with open(DATA / "cnf_stock_snapshot.csv", newline="") as f:
        return [dict(r) for r in csv.DictReader(f)]


@lru_cache(maxsize=1)
def _sku_prices() -> dict:
    with open(DATA / "sku_master.csv", newline="") as f:
        return {r["sku_code"].strip().upper(): r for r in csv.DictReader(f)}


def _clean_float(value: str) -> float:
    text = str(value or "").replace(",", "").strip()
    try:
        return float(text)
    except ValueError:
        return 0.0


def expiry_risk(cnf_code: str = "", limit: int = 25, offset: int = 0) -> dict:
    """Rank latest C&F batch positions by expiry horizon and PTS value."""
    from agent.rules import expiry_risk_status, parse_date

    rows = _stock_snapshot()
    dated = [(r, parse_date(r["snapshot_date"])) for r in rows]
    dated = [(r, d) for r, d in dated if d is not None]
    if not dated:
        return {"found": False, "outcome": "NEEDS_PERSON", "reason": "No valid snapshot date", "items": []}

    as_of = max(d for _, d in dated)
    latest = [r for r, d in dated if d == as_of]
    code = str(cnf_code).strip().upper()
    if code:
        latest = [r for r in latest if r["cnf_code"].strip().upper() == code]

    items = []
    skus = _sku_prices()
    for r in latest:
        qty = _clean_int(r["qty_on_hand_packs"])
        if qty <= 0 or not r["batch_no"].strip():
            continue
        expiry = parse_date(r["expiry_date"])
        risk = expiry_risk_status(as_of, expiry, qty)
        sku = skus.get(r["sku_code"].strip().upper(), {})
        pts = _clean_float(sku.get("pts_inr", 0))
        value = qty * pts
        outward = _clean_int(r["avg_monthly_outward_packs"])
        cover = round(qty / outward, 3) if outward else None
        if risk["status"] in {"BLOCKED", "REVIEW", "NEEDS_PERSON"}:
            items.append({
                "cnf_code": r["cnf_code"],
                "cnf_city": r["cnf_city"],
                "sku_code": r["sku_code"],
                "batch_no": r["batch_no"],
                "expiry_date": r["expiry_date"],
                "quantity_packs": qty,
                "pts_inr": pts,
                "value_inr": round(value, 2),
                "months_cover": cover,
                "risk": risk,
                "human_action_owner": "Head of Supply Chain",
            })

    items.sort(key=lambda x: (x["risk"]["status"] != "BLOCKED", -x["value_inr"]))
    safe_limit = max(1, min(int(limit or 25), 100))
    safe_offset = max(0, int(offset or 0))
    return {
        "found": True,
        "outcome": "REVIEW" if items else "PASS",
        "snapshot_date": as_of.isoformat(),
        "cnf_filter": code or "ALL",
        "item_count": len(items),
        "offset": safe_offset,
        "page_size": safe_limit,
        "has_more": safe_offset + safe_limit < len(items),
        "items": items[safe_offset:safe_offset + safe_limit],
        "human_action_owner": "Head of Supply Chain",
    }


@tool
def monitor_expiry(cnf_code: str = "", limit: int = 25, offset: int = 0) -> dict:
    """Rank near-expiry C&F stock from the latest snapshot; recommendations require human approval."""
    return expiry_risk(cnf_code, limit, offset)


def territory_allocation(cnf_code: str = "", limit: int = 25, offset: int = 0) -> dict:
    """Rank C&F/SKU positions by stock cover using the latest snapshot."""
    from agent.rules import allocation_status, parse_date

    rows = _stock_snapshot()
    dated = [(r, parse_date(r["snapshot_date"])) for r in rows]
    dated = [(r, d) for r, d in dated if d is not None]
    if not dated:
        return {"found": False, "outcome": "NEEDS_PERSON", "reason": "No valid snapshot date", "items": []}

    as_of = max(d for _, d in dated)
    latest = [r for r, d in dated if d == as_of]
    code = str(cnf_code).strip().upper()
    if code:
        latest = [r for r in latest if r["cnf_code"].strip().upper() == code]

    skus = _sku_prices()
    grouped = {}
    for r in latest:
        key = (r["cnf_code"].strip().upper(), r["sku_code"].strip().upper())
        qty = _clean_int(r["qty_on_hand_packs"])
        outward = _clean_int(r["avg_monthly_outward_packs"])
        if key not in grouped:
            grouped[key] = {"quantity": 0, "outward": outward, "cnf_city": r["cnf_city"]}
        grouped[key]["quantity"] += qty
        grouped[key]["outward"] = max(grouped[key]["outward"], outward)

    items = []
    for (cnf, sku_code), g in grouped.items():
        qty = g["quantity"]
        outward = g["outward"]
        status = allocation_status(qty, outward)
        if status["status"] not in {"SHORTAGE", "EXCESS", "NEEDS_PERSON"}:
            continue
        sku = skus.get(sku_code, {})
        pts = _clean_float(sku.get("pts_inr", 0))
        value = qty * pts
        items.append({
            "cnf_code": cnf,
            "cnf_city": g["cnf_city"],
            "sku_code": sku_code,
            "quantity_packs": qty,
            "avg_monthly_outward_packs": outward,
            "months_cover": round(qty / outward, 3) if outward else None,
            "pts_inr": pts,
            "value_inr": round(value, 2),
            "allocation": status,
            "recommended_review": "REQUEST_REPLENISHMENT" if status["status"] == "SHORTAGE" else "REVIEW_HOLD_OR_CDC_RETURN" if status["status"] == "EXCESS" else "NEEDS_PERSON",
            "human_action_owner": "Demand Planning and Supply Chain",
        })

    rank = {"SHORTAGE": 0, "EXCESS": 1, "NEEDS_PERSON": 2}
    items.sort(key=lambda x: (rank.get(x["allocation"]["status"], 9), -x["value_inr"]))
    safe_limit = max(1, min(int(limit or 25), 100))
    safe_offset = max(0, int(offset or 0))
    return {
        "found": True,
        "outcome": "REVIEW" if items else "PASS",
        "snapshot_date": as_of.isoformat(),
        "cnf_filter": code or "ALL",
        "item_count": len(items),
        "offset": safe_offset,
        "page_size": safe_limit,
        "has_more": safe_offset + safe_limit < len(items),
        "items": items[safe_offset:safe_offset + safe_limit],
        "human_action_owner": "Demand Planning and Supply Chain",
    }


@tool
def monitor_allocation(cnf_code: str = "", limit: int = 25, offset: int = 0) -> dict:
    """Rank C&F/SKU shortage and excess positions from the latest stock snapshot."""
    return territory_allocation(cnf_code, limit, offset)


TOOLS = [lookup_batch, lookup_claim, monitor_expiry, monitor_allocation, monitor_allocation]
