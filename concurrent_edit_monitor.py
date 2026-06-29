"""
Concurrent Edit Monitor — visualizes Alice/Bob catalog edit scenario.
Used by CI; no real database required.
"""

from __future__ import annotations

from dataclasses import dataclass

from product_service import ConcurrentEditResult, UpdateStatus, simulate_concurrent_edits


@dataclass
class EditMonitorResult:
    simulation: ConcurrentEditResult
    report: str


def run_edit_monitor(use_safe: bool) -> EditMonitorResult:
    sim = simulate_concurrent_edits(use_safe=use_safe)
    mode = "OPTIMISTIC LOCKING (Safe)" if use_safe else "LAST WRITE WINS (Vulnerable)"

    lines = [
        f"Product Editor — {mode}",
        "─────────────────────────────────────────────────────────────",
        "",
        "Scenario: Alice changes title, Bob changes description — Alice saves first.",
        "",
        f"👤 ALICE: {sim.alice_result.status.value} — {sim.alice_result.message}",
        f"👤 BOB:   {sim.bob_result.status.value} — {sim.bob_result.message}",
        "",
        f"📦 FINAL: title='{sim.final_product['title']}' | "
        f"desc='{sim.final_product['description'][:40]}...' | "
        f"version={sim.final_product['version']}",
        "",
        sim.description,
    ]

    if sim.data_lost:
        lines.extend(
            [
                "",
                "🔴 Alice's title 'Widget Pro Max' was LOST.",
                "Enterprise customer trust: DAMAGED",
            ],
        )
    elif sim.bob_result.status == UpdateStatus.CONFLICT:
        fields = sim.bob_result.conflict_fields or []
        lines.extend(
            [
                "",
                f"⚠️  Conflict fields changed by another user: {fields}",
                "✅ NO DATA LOST — Bob must review and re-submit with new version.",
            ],
        )

    return EditMonitorResult(simulation=sim, report="\n".join(lines))
