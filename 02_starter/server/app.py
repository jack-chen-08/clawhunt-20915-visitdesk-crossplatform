"""园区访客预约台 visitdesk —— FastAPI 后端 + 静态前端托管。

接口：
  GET  /api/health            健康检查
  GET  /api/visits            列表（page / page_size / status / q）
  GET  /api/visits/{vid}      单条详情
  POST /api/visits            新建预约单
  GET  /api/stats             按状态汇总
静态前端挂在 /（web/index.html）。
"""
import os

from fastapi import FastAPI, Header, HTTPException, Query, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from server import store
from server import visits as svc

WEB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")

app = FastAPI(title="visitdesk", version="1.0.0")


class VisitIn(BaseModel):
    visitor: str
    host: str
    visit_at: str
    company: str = ""
    purpose: str = ""
    gate: str = "北门"


@app.get("/api/health")
def health():
    doc = store.load()
    return {"status": "ok", "records": len(doc.get("visits", [])), "service": "visitdesk"}


@app.get("/api/visits")
def list_visits(
    page: int = Query(1),
    page_size: int = Query(8),
    status: str = Query(""),
    q: str = Query(""),
):
    doc = store.load()
    rows = svc.filter_rows(doc.get("visits", []), status, q)
    return svc.paginate(rows, page, page_size)


@app.get("/api/visits/{vid}")
def get_visit(vid: str):
    doc = store.load()
    for row in doc.get("visits", []):
        if row.get("id") == vid:
            return row
    raise HTTPException(status_code=404, detail="预约单 %s 不存在" % vid)


@app.post("/api/visits")
def create_visit(
    payload: VisitIn,
    response: Response,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
):
    rec, created = svc.create(payload.model_dump(), idempotency_key)
    response.status_code = 201 if created else 200
    return rec


@app.get("/api/stats")
def stats():
    doc = store.load()
    return svc.stats(doc.get("visits", []))


app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
