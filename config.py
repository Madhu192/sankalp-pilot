"""Policy numbers and source references used by Project Sankalp rules."""

POLICY = {
    "claim_windows": {
        "near_expiry_days_before": 90,
        "expired_days_after": 90,
        "breakage_days_after_invoice": 7,
        "short_supply_days_after_invoice": 7,
    },
    "credit_note_target_days": 30,
    "scheme_free_goods_cap_pct": 3.0,
    "expiry": {
        "blocked_days": 60,
        "review_days": 90,
    },
    "allocation": {
        "target_months": 2.0,
        "excess_months": 2.5,
        "shortage_months": 1.0,
    },
}

POLICY_REFERENCES = {
    "near_expiry": "CO-POL-014 v4.2 §5.2",
    "expired": "CO-POL-014 v4.2 §5.2",
    "breakage_in_transit": "CO-POL-014 v4.2 §5.2",
    "short_supply": "CO-POL-014 v4.2 §5.2",
    "quantity_limit": "CO-POL-014 v4.2 §5.5",
    "missing_invoice": "CO-POL-014 v4.2 §5.4",
    "credit_note_target": "CO-POL-014 v4.2 §5.6",
    "rsl_dispatch": "CO-POL-014 v4.2 §7.1",
    "cfa_blocked_stock": "CO-POL-014 v4.2 §7.2",
    "scheme_stock_limit": "CO-POL-014 v4.2 §4.5",
    "cfa_replenishment": "SC-AGR-CF-003 Schedule 2 §2.2",
}
