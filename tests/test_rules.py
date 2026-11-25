from datetime import date

from agent.rules import claim_window_status, quantity_limit_status, expiry_risk_status


def test_near_expiry_claim_at_start_of_window_passes():
    expiry = date(2026, 9, 30)
    result = claim_window_status("Near expiry", date(2026, 7, 2), expiry, None)
    assert result["status"] == "PASS"


def test_near_expiry_claim_before_window_rejects():
    expiry = date(2026, 9, 30)
    result = claim_window_status("Near expiry", date(2026, 7, 1), expiry, None)
    assert result["status"] == "REJECT"


def test_expired_claim_90_days_after_expiry_passes():
    expiry = date(2026, 6, 30)
    result = claim_window_status("Expired", date(2026, 9, 28), expiry, None)
    assert result["status"] == "PASS"


def test_expired_claim_after_90_days_rejects():
    expiry = date(2026, 6, 30)
    result = claim_window_status("Expired", date(2026, 9, 29), expiry, None)
    assert result["status"] == "REJECT"


def test_breakage_claim_within_seven_days_passes():
    invoice = date(2026, 8, 20)
    result = claim_window_status("Breakage in transit", date(2026, 8, 27), None, invoice)
    assert result["status"] == "PASS"


def test_quantity_equal_to_limit_passes():
    assert quantity_limit_status(100, 100)["status"] == "PASS"


def test_quantity_above_limit_rejects():
    assert quantity_limit_status(101, 100)["status"] == "REJECT"


def test_missing_quantity_match_needs_person():
    assert quantity_limit_status(100, None)["status"] == "NEEDS_PERSON"


def test_stock_at_60_days_is_blocked():
    result = expiry_risk_status(date(2026, 9, 30), date(2026, 11, 29), 100)
    assert result["status"] == "BLOCKED"


def test_stock_between_61_and_90_days_is_review():
    result = expiry_risk_status(date(2026, 9, 30), date(2026, 11, 30), 100)
    assert result["status"] == "REVIEW"


def test_stock_over_90_days_is_monitor():
    result = expiry_risk_status(date(2026, 9, 30), date(2027, 1, 1), 100)
    assert result["status"] == "MONITOR"


def test_missing_expiry_needs_person():
    result = expiry_risk_status(date(2026, 9, 30), None, 100)
    assert result["status"] == "NEEDS_PERSON"


def test_allocation_stock_below_one_month_is_shortage():
    from agent.rules import allocation_status

    assert allocation_status(900, 1000)["status"] == "SHORTAGE"


def test_allocation_stock_above_2_5_months_is_excess():
    from agent.rules import allocation_status

    assert allocation_status(2600, 1000)["status"] == "EXCESS"


def test_allocation_stock_between_limits_is_balanced():
    from agent.rules import allocation_status

    assert allocation_status(2000, 1000)["status"] == "BALANCED"
