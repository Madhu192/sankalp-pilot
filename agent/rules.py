"""Plain-Python claim rules. These functions never call a model or invent data."""

from datetime import date, datetime, timedelta

from config import POLICY, POLICY_REFERENCES


def parse_date(value: str) -> date | None:
    """Parse ISO, DMY numeric, or DMY month-name dates used by the extracts."""
    if not value:
        return None
    value = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d-%b-%Y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            pass
    return None


def claim_window_status(claim_type: str, claim_date: date, expiry_date: date | None,
                        invoice_date: date | None) -> dict:
    """Apply the numbered claim window in CO-POL-014 §5.2."""
    key = claim_type.lower().replace(" ", "_").replace("-", "_")

    if claim_type == "Near expiry":
        if expiry_date is None:
            return {"status": "NEEDS_PERSON", "reason": "Expiry date is missing", "rule": POLICY_REFERENCES["near_expiry"]}
        start = expiry_date - timedelta(days=POLICY["claim_windows"]["near_expiry_days_before"])
        inside = start <= claim_date <= expiry_date
    elif claim_type == "Expired":
        if expiry_date is None:
            return {"status": "NEEDS_PERSON", "reason": "Expiry date is missing", "rule": POLICY_REFERENCES["expired"]}
        end = expiry_date + timedelta(days=POLICY["claim_windows"]["expired_days_after"])
        inside = expiry_date <= claim_date <= end
    elif claim_type in ("Breakage in transit", "Short supply"):
        if invoice_date is None:
            return {"status": "NEEDS_PERSON", "reason": "Original invoice date is missing", "rule": POLICY_REFERENCES[key]}
        window_key = "breakage_days_after_invoice" if claim_type == "Breakage in transit" else "short_supply_days_after_invoice"
        inside = invoice_date <= claim_date <= invoice_date + timedelta(
            days=POLICY["claim_windows"][window_key]
        )
    else:
        return {"status": "NEEDS_PERSON", "reason": f"Unknown claim type: {claim_type}", "rule": "CO-POL-014 v4.2 §5.2"}

    if inside:
        return {"status": "PASS", "reason": "Claim date is inside the policy window", "rule": POLICY_REFERENCES[key]}
    return {"status": "REJECT", "reason": "Claim date is outside the policy window", "rule": POLICY_REFERENCES[key]}


def quantity_limit_status(claimed_qty: int, allowed_qty: int | None) -> dict:
    """Apply CO-POL-014 §5.5."""
    if allowed_qty is None:
        return {"status": "NEEDS_PERSON", "reason": "Original invoice quantity could not be matched", "rule": POLICY_REFERENCES["missing_invoice"]}
    if claimed_qty <= allowed_qty:
        return {"status": "PASS", "reason": "Claimed quantity is within invoiced plus free quantity", "rule": POLICY_REFERENCES["quantity_limit"]}
    return {"status": "REJECT", "reason": "Claimed quantity exceeds invoiced plus free quantity", "rule": POLICY_REFERENCES["quantity_limit"]}


def expiry_risk_status(as_of: date, expiry_date: date | None, quantity: int) -> dict:
    """Apply the C&F stock expiry thresholds in CO-POL-014 §§7.1–7.2."""
    if expiry_date is None:
        return {"status": "NEEDS_PERSON", "reason": "Expiry date is missing", "rule": POLICY_REFERENCES["cfa_blocked_stock"]}
    if quantity <= 0:
        return {"status": "NO_STOCK", "reason": "No stock is held in this batch position", "rule": POLICY_REFERENCES["cfa_blocked_stock"]}

    days_remaining = (expiry_date - as_of).days
    if days_remaining < 0:
        return {"status": "BLOCKED", "reason": "Batch is already expired", "rule": POLICY_REFERENCES["cfa_blocked_stock"]}
    if days_remaining <= POLICY["expiry"]["blocked_days"]:
        return {"status": "BLOCKED", "reason": f"{days_remaining} days to expiry; stock must be blocked", "rule": POLICY_REFERENCES["cfa_blocked_stock"]}
    if days_remaining <= POLICY["expiry"]["review_days"]:
        return {"status": "REVIEW", "reason": f"{days_remaining} days to expiry; review replenishment and FEFO", "rule": POLICY_REFERENCES["rsl_dispatch"]}
    return {"status": "MONITOR", "reason": f"{days_remaining} days to expiry", "rule": POLICY_REFERENCES["rsl_dispatch"]}


def allocation_status(quantity: int, outward_monthly: int) -> dict:
    """Classify C&F/SKU stock cover using the policy replenishment norms."""
    if quantity is None or outward_monthly is None:
        return {"status": "NEEDS_PERSON", "reason": "Stock or outward movement is missing", "rule": POLICY_REFERENCES["cfa_replenishment"]}
    if outward_monthly <= 0:
        if quantity <= 0:
            return {"status": "NO_STOCK", "reason": "No stock and no outward movement in the snapshot", "rule": POLICY_REFERENCES["cfa_replenishment"]}
        return {"status": "NEEDS_PERSON", "reason": "Positive stock but monthly outward movement is zero", "rule": POLICY_REFERENCES["cfa_replenishment"]}

    months_cover = quantity / outward_monthly
    if months_cover <= POLICY["allocation"]["shortage_months"]:
        return {"status": "SHORTAGE", "reason": f"Stock cover is {months_cover:.2f} months", "rule": POLICY_REFERENCES["cfa_replenishment"]}
    if months_cover > POLICY["allocation"]["excess_months"]:
        return {"status": "EXCESS", "reason": f"Stock cover is {months_cover:.2f} months", "rule": POLICY_REFERENCES["scheme_stock_limit"]}
    return {"status": "BALANCED", "reason": f"Stock cover is {months_cover:.2f} months", "rule": POLICY_REFERENCES["cfa_replenishment"]}
