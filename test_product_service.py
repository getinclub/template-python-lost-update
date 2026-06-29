"""CI grader — validates optimistic locking in product_service.py."""

import pytest

from concurrent_edit_monitor import run_edit_monitor
from product_service import (
    UpdateStatus,
    compare_versions,
    db,
    get_product_safe,
    simulate_concurrent_edits,
    update_product_safe,
)


@pytest.fixture(autouse=True)
def reset_db():
    db.initialize()
    yield
    db.initialize()


def test_vulnerable_version_loses_data():
    result = simulate_concurrent_edits(use_safe=False)
    assert result.data_lost is True
    assert result.final_product["title"] != "Widget Pro Max"


def test_get_product_safe_includes_version():
    product = get_product_safe(42)
    assert product is not None
    assert "version" in product
    assert product["version"] == 1


def test_concurrent_edits_no_data_loss():
    result = simulate_concurrent_edits(use_safe=True)
    assert result.data_lost is False
    assert result.final_product["title"] == "Widget Pro Max"


def test_bob_gets_conflict_on_stale_save():
    result = simulate_concurrent_edits(use_safe=True)
    assert result.bob_result.status == UpdateStatus.CONFLICT


def test_normal_update_succeeds():
    product = get_product_safe(42)
    version = product["version"]
    result = update_product_safe(42, {"price": 39.99}, version, "test_user")
    assert result.status == UpdateStatus.SUCCESS
    assert result.updated_product["price"] == 39.99
    assert result.updated_product["version"] == version + 1


def test_stale_version_returns_conflict():
    product = get_product_safe(42)
    stale_version = product["version"] - 1
    result = update_product_safe(42, {"price": 29.99}, stale_version, "stale_user")
    assert result.status == UpdateStatus.CONFLICT
    assert result.conflicting_version is not None
    assert result.attempted_data is not None


def test_conflict_includes_field_diff():
    product = get_product_safe(42)
    base_version = product["version"]
    update_product_safe(42, {"title": "New Title"}, base_version, "other_user")
    result = update_product_safe(42, {"description": "New Description"}, base_version, "bob")
    assert result.status == UpdateStatus.CONFLICT
    assert len(result.conflict_fields) > 0
    assert "title" in result.conflict_fields


def test_compare_versions_detects_changed_fields():
    base = {"title": "Widget Pro", "description": "Old", "price": 49.99}
    current = {"title": "Widget Pro Max", "description": "Old", "price": 49.99}
    fields = compare_versions(base, current, {"description": "New"})
    assert "title" in fields
    assert "description" not in fields


def test_sequential_updates_increment_version():
    for i in range(5):
        product = get_product_safe(42)
        result = update_product_safe(42, {"price": 10.0 + i}, product["version"], f"user_{i}")
        assert result.status == UpdateStatus.SUCCESS
    final = db.get_product(42)
    assert final["version"] == 6


def test_edit_monitor_passes():
    result = run_edit_monitor(use_safe=True)
    assert not result.simulation.data_lost
    assert "DATA LOST" not in result.report
    assert result.simulation.bob_result.status == UpdateStatus.CONFLICT
