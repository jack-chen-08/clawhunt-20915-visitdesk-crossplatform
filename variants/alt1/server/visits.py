"""预约单业务：筛选、分页、新建。

对外契约见 01_requirement/需求说明.md（分页页码 1 基）。
"""
import re

from fastapi import HTTPException

from server import store

PAGE_SIZE = 8
_TIME_RE = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$")
STATUSES = ("pending", "approved", "rejected", "done")


def filter_rows(rows, status="", q=""):
    out = list(rows)
    if status:
        out = [r for r in out if r.get("status") == status]
    needle = (q or "").strip().lower()
    if needle:
        out = [
            r
            for r in out
            if needle
            in (str(r.get("visitor", "")) + str(r.get("company", "")) + str(r.get("host", ""))).lower()
        ]
    return sorted(out, key=lambda r: r["id"])


def page_start(page, size):
    """1 基页码 → 0 基切片起点。"""
    return (page - 1) * size


def paginate(rows, page=1, page_size=PAGE_SIZE):
    try:
        size = int(page_size)
    except (TypeError, ValueError):
        size = PAGE_SIZE
    if size < 1:
        size = PAGE_SIZE
    if size > 50:
        size = 50
    try:
        p = max(1, int(page))
    except (TypeError, ValueError):
        p = 1
    total = len(rows)
    total_pages = max(1, -(-total // size))
    start = page_start(p, size)
    items = rows[start:start + size]
    return {
        "items": items,
        "total": total,
        "page": p,
        "page_size": size,
        "total_pages": total_pages,
        "has_next": (start + size) < total,
        "has_prev": p > 1,
    }


def stats(rows):
    counts = {s: 0 for s in STATUSES}
    for r in rows:
        key = r.get("status", "pending")
        counts[key] = counts.get(key, 0) + 1
    return {"total": len(rows), "by_status": counts}


def _next_id(doc):
    nums = [int(r["id"].split("-")[1]) for r in doc["visits"] if str(r.get("id", "")).startswith("V-")]
    return "V-%04d" % ((max(nums) if nums else 0) + 1)


def create(payload, key=None):
    """新建一条预约单，返回 (record, created)。"""
    visitor = str(payload.get("visitor") or "").strip()
    host = str(payload.get("host") or "").strip()
    visit_at = str(payload.get("visit_at") or "").strip()
    if not visitor or not host or not visit_at:
        raise HTTPException(status_code=422, detail="visitor / host / visit_at 必填")
    if not _TIME_RE.match(visit_at):
        raise HTTPException(status_code=422, detail="visit_at 需为 YYYY-MM-DD HH:MM")

    with store.locked():
        doc = store.load()
        signature = "|".join([visitor, host, visit_at])
        if key:
            hit = (doc.get("idempotency") or {}).get(key)
            if hit:
                for row in doc["visits"]:
                    if row.get("id") == hit:
                        return row, False
        for row in doc["visits"]:
            if "|".join([row.get("visitor", ""), row.get("host", ""), row.get("visit_at", "")]) == signature:
                return row, False
        rec = {
            "id": _next_id(doc),
            "visitor": visitor,
            "company": str(payload.get("company") or "").strip(),
            "host": host,
            "dept": "",
            "visit_at": visit_at,
            "gate": str(payload.get("gate") or "北门").strip(),
            "purpose": str(payload.get("purpose") or "").strip(),
            "status": "pending",
        }
        doc["visits"].append(rec)
        if key:
            doc.setdefault("idempotency", {})[key] = rec["id"]
        store.save(doc)
    return rec, True
