# Challenge: The Lost Update

Welcome to your GetIn Club Sandbox!

## Product Support — enterprise data integrity incident

**Customer Success:** Enterprise admin **Alice** spent 3 hours updating 200 product descriptions. This morning, half reverted. **Bob** saved after Alice — his blind UPDATE **silently overwrote** her work. No error, no warning.

**Root cause:** Last-write-wins with no `version` check on UPDATE.

---

## The trap

```
Alice saves: title="Widget Pro Max"     → version=2 ✅
Bob saves:   description="Best 2024"  → blind UPDATE, title reverts ❌
Alice's change: GONE
```

---

## Your task

Implement optimistic locking in **`product_service.py`**:

### 1. `get_product_safe(product_id)`
Return the full product **including `version`**.

### 2. `update_product_safe(product_id, data, expected_version, updated_by)`
- Use `db.update_product()` with `expected_version`
- **SUCCESS** when version matches
- **CONFLICT** when version mismatch — return `conflicting_version`, `attempted_data`, and `conflict_fields` via `compare_versions()`

### 3. `compare_versions(base, current, attempted)`
Return fields where `base[key] != current[key]` (ignore `version`, `updated_at`, `updated_by`, `id`).

**Hint:**

```python
success, updated = db.update_product(product_id, data, expected_version, updated_by)
if success:
    return UpdateResult(UpdateStatus.SUCCESS, "Product updated successfully", updated_product=updated)

base = db.get_snapshot(product_id, expected_version)
conflict_fields = compare_versions(
    {k: base[k] for k in ("title", "description", "price")},
    current,
    data,
)
return UpdateResult(UpdateStatus.CONFLICT, "...", conflicting_version=current, ...)
```

Do **not** modify `ProductDB`, `get_product_vulnerable`, or `update_product_vulnerable`.

---

## Expected monitor (after fix)

```text
👤 ALICE: success
👤 BOB:   conflict
📦 FINAL: title='Widget Pro Max'  ← Alice preserved
✅ CONFLICT DETECTED — No data was lost.
```

---

## Local setup

```bash
pip install -r requirements.txt
pytest -v
```

---

## Workflow

1. Fix `get_product_safe`, `update_product_safe`, and `compare_versions`.
2. Run `pytest -v`.
3. Commit, push, open a PR against `main`.

## Push as GitHub template

Repo name: **`template-python-lost-update`**

Enable **Settings → Template repository** after pushing to your org.

---

## Book vs Prod

| Book | Prod |
|------|------|
| UPDATE sets new values | `WHERE version = ?` or silent overwrites destroy user work |

## Pairing

| Sim | Strategy |
|-----|----------|
| **The Frozen Checkout** | Pessimistic lock ordering |
| **The Lost Update** | Optimistic version column |

## Want the full sprint?

Step up to **Database Concurrency Sprint** — pessimistic + optimistic locking, pools, and distributed transactions.
