"""
The Lost Update — implement optimistic locking in product_service.py.

Edit get_product_safe(), update_product_safe(), and compare_versions() only.
Do not modify simulated database infrastructure below.
"""

import threading
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

# ── Simulated database (DO NOT MODIFY) ──────────────────────────────────────


class ProductDB:
    """Simulates a products table with version tracking."""

    def __init__(self) -> None:
        self._products: dict[int, dict] = {}
        self._snapshots: dict[tuple[int, int], dict] = {}
        self._update_count = 0
        self._conflict_count = 0
        self._lock = threading.Lock()

    def initialize(self) -> None:
        self._products = {
            42: {
                "id": 42,
                "title": "Widget Pro",
                "description": "Professional widget for experts",
                "price": 49.99,
                "version": 1,
                "updated_at": "2024-01-15T10:00:00Z",
                "updated_by": "system",
            },
            17: {
                "id": 17,
                "title": "Gadget Lite",
                "description": "Lightweight gadget for everyday use",
                "price": 19.99,
                "version": 1,
                "updated_at": "2024-01-15T10:00:00Z",
                "updated_by": "system",
            },
        }
        self._snapshots = {}
        for pid, product in self._products.items():
            self._snapshots[(pid, product["version"])] = dict(product)
        self._update_count = 0
        self._conflict_count = 0

    def get_product(self, product_id: int) -> Optional[dict]:
        product = self._products.get(product_id)
        return dict(product) if product else None

    def get_snapshot(self, product_id: int, version: int) -> Optional[dict]:
        snap = self._snapshots.get((product_id, version))
        return dict(snap) if snap else None

    def update_product(
        self,
        product_id: int,
        data: dict,
        expected_version: int,
        updated_by: str,
    ) -> tuple[bool, Optional[dict]]:
        with self._lock:
            self._update_count += 1
            product = self._products.get(product_id)
            if not product:
                return False, None

            if product["version"] != expected_version:
                self._conflict_count += 1
                return False, dict(product)

            self._snapshots[(product_id, expected_version)] = dict(product)
            product["title"] = data.get("title", product["title"])
            product["description"] = data.get("description", product["description"])
            product["price"] = data.get("price", product["price"])
            product["version"] += 1
            product["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            product["updated_by"] = updated_by
            self._snapshots[(product_id, product["version"])] = dict(product)
            return True, dict(product)

    def get_stats(self) -> dict:
        return {
            "total_updates_attempted": self._update_count,
            "conflicts_detected": self._conflict_count,
        }


db = ProductDB()

# ── Data classes ───────────────────────────────────────────────────────────────


class UpdateStatus(Enum):
    SUCCESS = "success"
    CONFLICT = "conflict"
    NOT_FOUND = "not_found"


@dataclass
class UpdateResult:
    status: UpdateStatus
    message: str
    updated_product: Optional[dict] = None
    conflicting_version: Optional[dict] = None
    attempted_data: Optional[dict] = None
    conflict_fields: list = field(default_factory=list)


# ── Vulnerable reference (DO NOT MODIFY — used by tests to demo lost update) ───


def get_product_vulnerable(product_id: int) -> Optional[dict]:
    product = db.get_product(product_id)
    if product:
        return {
            "id": product["id"],
            "title": product["title"],
            "description": product["description"],
            "price": product["price"],
        }
    return None


def update_product_vulnerable(product_id: int, data: dict, updated_by: str) -> UpdateResult:
    product = db.get_product(product_id)
    if not product:
        return UpdateResult(UpdateStatus.NOT_FOUND, f"Product {product_id} not found")

    db._products[product_id]["title"] = data.get("title", product["title"])
    db._products[product_id]["description"] = data.get("description", product["description"])
    db._products[product_id]["price"] = data.get("price", product["price"])
    db._products[product_id]["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    db._products[product_id]["updated_by"] = updated_by
    db._products[product_id]["version"] = product["version"] + 1

    return UpdateResult(
        UpdateStatus.SUCCESS,
        "Product updated successfully",
        updated_product=dict(db._products[product_id]),
    )


# ── YOUR FIX ─────────────────────────────────────────────────────────────────


def get_product_safe(product_id: int) -> Optional[dict]:
    """
    Return product data WITH the current version.
    The client must send this version back when updating.
    """
    product = db.get_product(product_id)
    if product:
        # TODO: return product including version field
        pass
    return None


def update_product_safe(
    product_id: int,
    data: dict,
    expected_version: int,
    updated_by: str,
) -> UpdateResult:
    """
    Optimistic locking: reject stale writes with CONFLICT + field diff.
    """
    # TODO: check version, call db.update_product, return SUCCESS or CONFLICT
    pass


def compare_versions(base: dict, current: dict, attempted: dict) -> list:
    """
    Return field names changed by another user since base was read.
    Ignore metadata: version, updated_at, updated_by, id.
    """
    # TODO: compare base vs current for data fields
    pass


# ── Simulation harness (used by tests) ───────────────────────────────────────


@dataclass
class ConcurrentEditResult:
    alice_result: UpdateResult
    bob_result: UpdateResult
    final_product: dict
    data_lost: bool
    description: str


def simulate_concurrent_edits(use_safe: bool = False) -> ConcurrentEditResult:
    db.initialize()
    get_fn = get_product_safe if use_safe else get_product_vulnerable
    update_fn = update_product_safe if use_safe else update_product_vulnerable

    alice_view = get_fn(42)
    bob_view = get_fn(42)

    alice_version = alice_view["version"] if use_safe and alice_view else None
    bob_version = bob_view["version"] if use_safe and bob_view else None

    alice_changes = {"title": "Widget Pro Max"}
    bob_changes = {"description": "Best widget of 2024 — now with AI features"}

    if use_safe:
        alice_result = update_fn(42, alice_changes, alice_version, "alice")
        bob_result = update_fn(42, bob_changes, bob_version, "bob")
    else:
        alice_result = update_fn(42, alice_changes, "alice")
        # Vulnerable: Bob submits stale title from his read-time snapshot (last write wins)
        bob_stale = {
            "title": bob_view["title"],
            "description": bob_changes["description"],
        }
        bob_result = update_fn(42, bob_stale, "bob")

    final_product = db.get_product(42)
    data_lost = final_product["title"] != "Widget Pro Max"

    if data_lost:
        desc = (
            "❌ DATA LOST! Alice changed the title to 'Widget Pro Max', "
            f"but the final title is '{final_product['title']}'. "
            "Bob's save silently overwrote Alice's work."
        )
    elif bob_result.status == UpdateStatus.CONFLICT:
        desc = (
            "✅ CONFLICT DETECTED! Bob was notified that Alice modified the product. "
            "No data was lost."
        )
    else:
        desc = "✅ Both updates applied successfully and safely."

    return ConcurrentEditResult(
        alice_result=alice_result,
        bob_result=bob_result,
        final_product=final_product,
        data_lost=data_lost,
        description=desc,
    )
