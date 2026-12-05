"""Tests that run without an API key. Add one test for every rule you put in code."""
from agent.tools import batch_record, validate_claim


def test_known_batch_is_found():
    rec = batch_record("K2300101")
    assert rec["found"] is True
    assert rec["sku_code"] == "PFL1001"


def test_unknown_batch_is_reported_not_invented():
    rec = batch_record("ZZ999")
    assert rec["found"] is False


def test_batch_lookup_ignores_case_and_spaces():
    assert batch_record("  k2300101 ")["found"] is True


def test_claim_over_quantity_limit_is_rejected():
    rec = validate_claim("CLM-2502-00090")
    assert rec["outcome"] == "REJECT"
    assert rec["claimed_quantity"] == 5485
    assert rec["allowed_quantity"] == 4021
    assert rec["quantity_check"]["rule"] == "CO-POL-014 v4.2 §5.5"


def test_valid_pending_claim_is_passed_for_person_review():
    rec = validate_claim("CLM-2607-02627")
    assert rec["outcome"] == "PASS"
    assert rec["status_in_register"] == "Pending"
    assert rec["human_action_owner"] == "Commercial Finance"


def test_unknown_claim_needs_person():
    rec = validate_claim("ZZZ")
    assert rec["found"] is False
    assert rec["outcome"] == "NEEDS_PERSON"


def test_expiry_monitor_returns_latest_snapshot():
    from agent.tools import expiry_risk

    rec = expiry_risk("", 10)
    assert rec["found"] is True
    assert rec["snapshot_date"] == "2026-09-30"
    assert rec["human_action_owner"] == "Head of Supply Chain"


def test_expiry_monitor_filters_cnf():
    from agent.tools import expiry_risk

    rec = expiry_risk("CF-N02", 10)
    assert rec["found"] is True
    assert all(item["cnf_code"] == "CF-N02" for item in rec["items"])


def test_territory_allocation_returns_latest_snapshot():
    from agent.tools import territory_allocation

    rec = territory_allocation("", 10)
    assert rec["found"] is True
    assert rec["snapshot_date"] == "2026-09-30"
    assert rec["human_action_owner"] == "Demand Planning and Supply Chain"


def test_territory_allocation_filters_cnf():
    from agent.tools import territory_allocation

    rec = territory_allocation("CF-N02", 10)
    assert rec["found"] is True
    assert all(item["cnf_code"] == "CF-N02" for item in rec["items"])


def test_territory_allocation_pages_have_distinct_items_and_stable_total():
    from agent.tools import territory_allocation

    first = territory_allocation("", 10, 0)
    second = territory_allocation("", 10, 10)

    assert first["item_count"] == second["item_count"]
    assert len(first["items"]) == len(second["items"]) == 10
    assert first["offset"] == 0
    assert second["offset"] == 10
    assert first["has_more"] is True
    assert len({(item["cnf_code"], item["sku_code"]) for item in first["items"] + second["items"]}) == 20
