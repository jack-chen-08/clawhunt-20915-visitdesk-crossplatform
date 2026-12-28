#!/usr/bin/env python3
"""visitdesk（园区访客预约台）跨端适配验收器 —— 单入口。

用法：
    python3 04_verifier/verifier.py --target <workspace 目录>

判定：全部断言通过 exit 0；任一失败 exit 1；末行输出 `N passed / M failed`。
断言全部取可测量口径（状态码 / 字段值 / scrollWidth 与 innerWidth / 元素矩形 /
行数差），不限定实现写法；两个视口各跑一遍：390x844（窄屏）与 1280x800（宽屏）。
"""
import argparse
import json
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from helpers import (  # noqa: E402
    Recorder,
    as_json,
    distinct_lefts,
    http,
    launch_browser,
    metrics,
    rects,
    reset_scroll,
    row_ids,
    start_server,
)

OLD_WORDS = ["派工", "保养计划", "保养项", "工单", "work_order", "maint-dispatch", "BoardPanel", "board-context", "dispatch.py"]
EXT_RE = re.compile(r"https?://|//cdn\.|unpkg\.com|jsdelivr", re.I)
BREAK_RE = re.compile(r"matchMedia\(|@media|innerWidth\s*[<>]=?")
TEXT_EXT = (".py", ".js", ".jsx", ".mjs", ".css", ".html", ".md", ".json", ".txt", ".yml", ".yaml", ".toml")
NARROW = {"width": 390, "height": 844}
WIDE = {"width": 1280, "height": 800}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv"}


def walk_text(root, skip_vendor=False):
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        if skip_vendor and os.path.basename(base) == "vendor":
            continue
        for name in files:
            path = os.path.join(base, name)
            if skip_vendor and os.path.sep + "vendor" + os.path.sep in path:
                continue
            if not name.endswith(TEXT_EXT):
                continue
            yield path


def read_text(path):
    with open(path, "r", encoding="utf-8", errors="ignore") as fh:
        return fh.read()


def parse_args():
    ap = argparse.ArgumentParser(description="visitdesk 跨端适配验收器")
    ap.add_argument("--target", default=os.path.join(HERE, "..", "02_starter"), help="待验 workspace 目录")
    ap.add_argument("--keep", action="store_true", help="保留临时工作目录（排障用）")
    return ap.parse_args()


def main():
    args = parse_args()
    target = os.path.abspath(args.target)
    rec = Recorder()
    if not os.path.isdir(target):
        print("target 不存在: %s" % target)
        return 2
    for need in ("server/app.py", "web/index.html", "data/visits.json"):
        if not os.path.exists(os.path.join(target, need)):
            print("target 缺少 %s: %s" % (need, target))
            return 2

    tmp = tempfile.mkdtemp(prefix="vd-verify-")
    ws = os.path.join(tmp, "ws")
    shutil.copytree(target, ws, ignore=shutil.ignore_patterns(".git", "node_modules", "__pycache__", "*.pyc"))

    # ---------- P：包面与离线（跑在副本上，不动 target） ----------
    def p01():
        hits = []
        scanned = 0
        for path in walk_text(ws, skip_vendor=True):
            scanned += 1
            text = read_text(path)
            for word in OLD_WORDS:
                if word in text:
                    hits.append("%s:%s" % (os.path.relpath(path, ws), word))
        return (not hits), ("scanned=%d files, 残留=%s" % (scanned, hits[:4] if hits else "无"))

    rec.guard("P01", "无旧域名词残留（母本改名彻底）", p01)

    def p02():
        hits = []
        for path in walk_text(os.path.join(ws, "web"), skip_vendor=True):
            m = EXT_RE.search(read_text(path))
            if m:
                hits.append("%s:%s" % (os.path.relpath(path, ws), m.group(0)))
        return (not hits), ("外链=%s" % (hits[:3] if hits else "无（离线可跑）"))

    rec.guard("P02", "前端无外网/CDN 引用", p02)

    doc = json.loads(read_text(os.path.join(ws, "data", "visits.json")))
    visits = sorted(doc.get("visits", []), key=lambda r: r["id"])
    ids = [r["id"] for r in visits]

    port = __import__("helpers").free_port()
    proc, base, log = start_server(ws, port, os.path.join(ws, "data", "visits.json"), os.path.join(tmp, "server.log"))
    print("target=%s  base=%s" % (os.path.relpath(target), base), flush=True)

    try:
        # ---------- P03：静态资源本地可达 ----------
        def p03():
            html = read_text(os.path.join(ws, "web", "index.html"))
            refs = re.findall(r'(?:src|href)="([^"]+)"', html)
            if not refs:
                return False, "index.html 未引任何静态资源"
            bad = []
            for ref in refs:
                if ref.startswith("data:") or ref.startswith("http"):
                    bad.append(ref)
                    continue
                path = ref.split("?")[0].lstrip("./")
                status, text = http("GET", base + "/" + path)
                if status != 200 or len(text) < 40:
                    bad.append("%s->%d" % (ref, status))
            return (not bad), ("refs=%d, 异常=%s" % (len(refs), bad[:3] if bad else "无"))

        rec.guard("P03", "index.html 引用的本地静态资源均可 200 取回", p03)

        # ---------- A：后端基线 ----------
        def a01():
            status, text = http("GET", base + "/api/health")
            body = as_json(text) or {}
            n = body.get("records", body.get("total"))
            return (status == 200 and n == 36), ("http=%d records=%s" % (status, n))

        rec.guard("A01", "健康检查 200 且报 36 条种子数据", a01)

        def a02():
            status, text = http("GET", base + "/api/visits?page=1&page_size=8")
            body = as_json(text) or {}
            items = body.get("items") or []
            need = {"id", "visitor", "host", "visit_at", "status"}
            shaped = all(need.issubset(set(r.keys())) for r in items) and len(items) == 8
            ok = status == 200 and body.get("total") == 36 and body.get("total_pages") == 5 and shaped and len(ids) == 36
            return ok, ("http=%d total=%s pages=%s items=%d 字段齐=%s" % (status, body.get("total"), body.get("total_pages"), len(items), shaped))

        rec.guard("A02", "列表接口字段齐、total=36、total_pages=5、首页 8 条", a02)

        def a03():
            status, text = http("GET", base + "/api/visits/" + ids[0])
            body = as_json(text) or {}
            status2, text2 = http("GET", base + "/api/visits/NOPE-9999")
            body2 = as_json(text2) or {}
            ok = status == 200 and body.get("id") == ids[0] and status2 == 404 and bool(str(body2.get("detail", "")).strip())
            return ok, ("detail_http=%d id=%s 404_http=%d detail=%s" % (status, body.get("id"), status2, str(body2.get("detail", ""))[:24]))

        rec.guard("A03", "单条详情 200；不存在返回 404 JSON 带 detail", a03)

        # ---------- D：分页边界（API） ----------
        def d01():
            status, text = http("GET", base + "/api/visits?page=1&page_size=8")
            items = (as_json(text) or {}).get("items") or []
            got = [r.get("id") for r in items]
            ok = got[:1] == [ids[0]] and got[-1:] == [ids[7]]
            return ok, ("page1=%s..%s 期望=%s..%s" % (got[:1], got[-1:], ids[0], ids[7]))

        rec.guard("D01", "页码 1 基：page=1 取到第 1..8 条", d01)

        def d02():
            s1, t1 = http("GET", base + "/api/visits?page=1&page_size=8")
            s2, t2 = http("GET", base + "/api/visits?page=2&page_size=8")
            a = [(r.get("id")) for r in ((as_json(t1) or {}).get("items") or [])]
            b = [(r.get("id")) for r in ((as_json(t2) or {}).get("items") or [])]
            ok = s1 == 200 and s2 == 200 and b[:1] == [ids[8]] and not (set(a) & set(b))
            return ok, ("page2[0]=%s 期望=%s 交集=%d" % (b[:1], ids[8], len(set(a) & set(b))))

        rec.guard("D02", "page=2 首条为第 9 条且与 page=1 无重叠", d02)

        def d03():
            status, text = http("GET", base + "/api/visits?page=999&page_size=8")
            body = as_json(text) or {}
            ok = status == 200 and body.get("items") == [] and body.get("total") == 36
            return ok, ("http=%d items=%d total=%s" % (status, len(body.get("items") or []), body.get("total")))

        rec.guard("D03", "越界页码返回空列表且 total 不变、不 500", d03)

        def g02():
            s1, t1 = http("GET", base + "/api/visits?page=1&page_size=4")
            b = as_json(t1) or {}
            ok = s1 == 200 and len(b.get("items") or []) == 4 and b.get("total_pages") == 9 and b.get("page_size") == 4
            return ok, ("items=%d pages=%s page_size=%s" % (len(b.get("items") or []), b.get("total_pages"), b.get("page_size")))

        rec.guard("G02", "page_size 参数生效（4 条/页 → 9 页）", g02)

        # ---------- 浏览器：双视口 ----------
        pw, browser = launch_browser()
        wide_ctx = browser.new_context(viewport=WIDE)
        narrow_ctx = browser.new_context(viewport=NARROW)
        wide_lefts = []
        try:
            page = wide_ctx.new_page()
            page_errors = []
            page.on("pageerror", lambda exc: page_errors.append(str(exc)))
            page.goto(base + "/", wait_until="load")
            page.wait_for_selector('[data-testid="visit-row"]', timeout=15000)
            reset_scroll(page)

            def b00():
                return (not page_errors), ("pageerror=%s" % (page_errors[:1] if page_errors else "无"))

            rec.guard("B00", "宽屏首屏无未捕获 JS 错误", b00)

            def b01():
                m = metrics(page)
                return (m["scrollWidth"] <= m["innerWidth"] + 1), ("scrollWidth=%d innerWidth=%d" % (m["scrollWidth"], m["innerWidth"]))

            rec.guard("B01", "宽屏 1280x800 无横向溢出", b01)

            def b02():
                sel = '[data-testid="panel-left"], [data-testid="panel-main"], [data-testid="panel-right"]'
                rs = rects(page, sel)
                wide_lefts.extend(distinct_lefts(rs))
                inside = all(r["x"] >= -0.5 and r["right"] <= WIDE["width"] + 0.5 for r in rs)
                ok = len(rs) == 3 and inside and len(set(wide_lefts)) == 3
                return ok, ("面板=%d 列数=%d 全在视口=%s" % (len(rs), len(set(wide_lefts)), inside))

            rec.guard("B02", "宽屏三栏并排且都在视口内", b02)

            def b03():
                got = row_ids(page)
                ok = len(got) == 8 and got[:1] == [ids[0]]
                return ok, ("行数=%d 首行=%s 期望=%s" % (len(got), got[:1], ids[0]))

            rec.guard("B03", "宽屏首页 8 行、首行编号为第 1 条", b03)

            def b04():
                rs = rects(page, '[data-testid="toolbar"] button')
                inside = all(r["x"] >= -0.5 and r["right"] <= WIDE["width"] + 0.5 and r["w"] > 0 for r in rs)
                ok = len(rs) >= 5 and inside
                return ok, ("按钮=%d 全在视口=%s" % (len(rs), inside))

            rec.guard("B04", "宽屏工具栏按钮全部在视口内", b04)

            def b05():
                page.click('[data-testid="visit-row"]')
                page.wait_for_function(
                    "(exp) => { const el = document.querySelector('[data-testid=\"detail-id\"]'); return el && el.textContent.trim() === exp; }",
                    arg=ids[0],
                    timeout=6000,
                )
                txt = page.inner_text('[data-testid="detail-id"]').strip()
                return (txt == ids[0]), ("detail-id=%s 期望=%s" % (txt, ids[0]))

            rec.guard("B05", "点首行后详情面板显示该行编号", b05)

            # D04/D05：UI 分页对位与末页
            def wait_page(n):
                page.wait_for_function(
                    "(n) => { const el = document.querySelector('[data-testid=\"page-info\"]'); return el && el.textContent.replace(/\\s+/g, ' ').indexOf('第 ' + n + ' /') >= 0; }",
                    arg=n,
                    timeout=8000,
                )

            def d04():
                page.click('[data-testid="btn-next"]')
                wait_page(2)
                got = row_ids(page)
                return (got[:1] == [ids[8]]), ("第2页首行=%s 期望=%s" % (got[:1], ids[8]))

            rec.guard("D04", "UI 下一页后首行编号为第 9 条（1 基对位）", d04)

            def d05():
                for n in (3, 4, 5):
                    page.click('[data-testid="btn-next"]')
                    wait_page(n)
                got = row_ids(page)
                disabled = page.is_disabled('[data-testid="btn-next"]')
                ok = len(got) == 4 and disabled and got[:1] == [ids[32]]
                return ok, ("末页行数=%d 首行=%s next_disabled=%s" % (len(got), got[:1], disabled))

            rec.guard("D05", "UI 末页非空（4 条）且下一页禁用", d05)

            # ---------- 窄屏 ----------
            npage = narrow_ctx.new_page()
            nerrors = []
            npage.on("pageerror", lambda exc: nerrors.append(str(exc)))
            npage.goto(base + "/", wait_until="load")
            npage.wait_for_selector('[data-testid="visit-row"]', timeout=15000)
            reset_scroll(npage)

            def c01():
                got = npage.evaluate(
                    "() => { const m = document.querySelector('meta[name=\"viewport\"]'); return m ? (m.getAttribute('content') || '') : null; }"
                )
                ok = bool(got) and "width=device-width" in got.replace(" ", "")
                return ok, ("viewport=%s" % got)

            rec.guard("C01", "viewport meta 存在且含 width=device-width", c01)

            def c02():
                m = metrics(npage)
                return (m["scrollWidth"] <= NARROW["width"] + 1), ("scrollWidth=%d innerWidth=%d" % (m["scrollWidth"], m["innerWidth"]))

            rec.guard("C02", "窄屏 390x844 无横向溢出（scrollWidth<=innerWidth）", c02)

            def c03():
                sel = '[data-testid="panel-left"], [data-testid="panel-main"], [data-testid="panel-right"]'
                rs = rects(npage, sel)
                inside = all(r["x"] >= -0.5 and r["right"] <= NARROW["width"] + 0.5 for r in rs)
                narrow_cols = distinct_lefts(rs)
                ok = len(rs) == 3 and inside and len(narrow_cols) <= max(1, len(set(wide_lefts)) - 1)
                return ok, ("面板=%d 窄屏列数=%d 宽屏列数=%d 全在视口=%s" % (len(rs), len(narrow_cols), len(set(wide_lefts)), inside))

            rec.guard("C03", "窄屏三栏改堆叠（列数下降）且全部落在视口内", c03)

            def c04():
                rs = rects(npage, '[data-testid="toolbar"] button')
                inside = all(r["x"] >= -0.5 and r["right"] <= NARROW["width"] + 0.5 and r["w"] > 0 for r in rs)
                ok = len(rs) >= 5 and inside
                over = [round(r["right"], 1) for r in rs if r["right"] > NARROW["width"] + 0.5]
                return ok, ("按钮=%d 全在视口=%s 越界右边界=%s" % (len(rs), inside, over[:4]))

            rec.guard("C04", "窄屏工具栏按钮 bounding_box 全在视口内", c04)

            def c05():
                hits = []
                for path in walk_text(os.path.join(ws, "web"), skip_vendor=True):
                    if BREAK_RE.search(read_text(path)):
                        hits.append(os.path.relpath(path, ws))
                return bool(hits), ("断点机制出处=%s" % (hits[:3] if hits else "无"))

            rec.guard("C05", "存在响应式断点机制（matchMedia/@media/innerWidth 比较）", c05)

            # ---------- 错误态 ----------
            epage = wide_ctx.new_page()
            eerr = []
            epage.on("pageerror", lambda exc: eerr.append(str(exc)))

            def _fail(route):
                route.fulfill(status=500, content_type="application/json", body='{"detail":"verifier injected 500"}')

            epage.route("**/api/visits*", _fail)
            epage.goto(base + "/", wait_until="load")
            try:
                epage.wait_for_selector('[data-testid="error-state"]', timeout=4000)
            except Exception:  # noqa: BLE001
                pass

            def e02():
                el = epage.query_selector('[data-testid="error-state"]')
                txt = el.inner_text().strip() if el else ""
                if not txt:
                    txt = epage.inner_text("body")
                    if not re.search(r"失败|错误|重试|error", txt, re.I):
                        txt = ""
                ok = len(txt) >= 4 and bool(re.search(r"失败|错误|重试|error", txt, re.I))
                return ok, ("错误态文本=%s" % (txt.replace("\n", " ")[:48] or "空"))

            rec.guard("E02", "接口 500 时页面出现可读错误态文案（非空白）", e02)

            def e03():
                epage.unroute("**/api/visits*")
                btn = epage.query_selector('[data-testid="btn-retry"]')
                if not btn:
                    return False, "错误态无重试按钮"
                btn.click()
                epage.wait_for_selector('[data-testid="visit-row"]', timeout=8000)
                n = epage.locator('[data-testid="visit-row"]').count()
                return (n >= 1), ("重试后行数=%d" % n)

            rec.guard("E03", "错误态可恢复：重试按钮存在且点击后列表回来", e03)

            # ---------- 写接口断言 ----------
            def _total():
                _s, t = http("GET", base + "/api/visits?page=1&page_size=8")
                return (as_json(t) or {}).get("total")

            def f01():
                before = _total()
                body = {"visitor": "验收访客甲", "company": "验收单位", "host": "沈兰", "visit_at": "2027-01-05 09:00", "gate": "北门", "purpose": "验收幂等"}
                hdr = {"Idempotency-Key": "vd-verify-key-1"}
                s1, t1 = http("POST", base + "/api/visits", body=body, headers=hdr)
                s2, t2 = http("POST", base + "/api/visits", body=body, headers=hdr)
                b1 = as_json(t1) or {}
                b2 = as_json(t2) or {}
                after = _total()
                ok = s1 in (200, 201) and s2 in (200, 201) and b1.get("id") and b1.get("id") == b2.get("id") and after == before + 1
                return ok, ("第一次=%d/%s 第二次=%d/%s total=%s->%s" % (s1, b1.get("id"), s2, b2.get("id"), before, after))

            rec.guard("F01", "同 Idempotency-Key 两次 POST 只落 1 条且返回同 id", f01)

            def g01():
                _s, t = http("GET", base + "/api/visits?page=1&page_size=50")
                items = (as_json(t) or {}).get("items") or []
                rec_row = None
                for row in items:
                    if row.get("visitor") == "验收访客甲":
                        rec_row = row
                ok = bool(rec_row) and rec_row.get("status") == "pending" and bool(re.match(r"^V-\d{4}$", rec_row.get("id", "")))
                return ok, ("新建记录=%s status=%s" % ((rec_row or {}).get("id"), (rec_row or {}).get("status")))

            rec.guard("G01", "新建记录 id 形如 V-nnnn、status 默认 pending", g01)

            def f03():
                _s, t = http("GET", base + "/api/visits?page=1&page_size=8")
                before = (as_json(t) or {}).get("total")
                s, t2 = http("POST", base + "/api/visits", body={"host": "沈兰", "visit_at": "2027-01-05 11:00"})
                _s, t3 = http("GET", base + "/api/visits?page=1&page_size=8")
                after = (as_json(t3) or {}).get("total")
                ok = 400 <= s < 500 and before == after
                return ok, ("缺必填字段 http=%d total=%s->%s" % (s, before, after))

            rec.guard("F03", "缺必填字段被 4xx 拒绝且不落库", f03)

            def e01():
                s, t = http("POST", base + "/api/visits", raw="{not json", headers={"Content-Type": "application/json"})
                body = as_json(t)
                ok = 400 <= s < 500 and isinstance(body, dict) and "detail" in body
                return ok, ("畸形 JSON http=%d 是 JSON=%s" % (s, isinstance(body, dict)))

            rec.guard("E01", "畸形请求体返回 4xx JSON 信封（含 detail），不 500", e01)

            # ---------- 提交幂等（UI 双击） ----------
            def f02():
                fpage = wide_ctx.new_page()
                fpage.goto(base + "/", wait_until="load")
                fpage.wait_for_selector('[data-testid="form-submit"]', timeout=15000)
                before = _total()
                fpage.fill('[data-testid="form-visitor"]', "验收访客乙")
                fpage.fill('[data-testid="form-host"]', "沈兰")
                fpage.fill('[data-testid="form-visit_at"]', "2027-01-05 10:30")
                clicked = fpage.evaluate(
                    """() => { const b = document.querySelector('[data-testid="form-submit"]'); if (!b) return false; b.click(); b.click(); return true; }"""
                )
                fpage.wait_for_timeout(1800)
                after = _total()
                fpage.close()
                return (clicked and after == before + 1), ("双击前=%s 双击后=%s 增量=%s" % (before, after, (after - before) if isinstance(after, int) and isinstance(before, int) else "?"))

            rec.guard("F02", "UI 快速双击提交只新增 1 条（幂等）", f02)
        finally:
            try:
                browser.close()
                pw.stop()
            except Exception:  # noqa: BLE001
                pass

    finally:
        proc.kill()
        try:
            log.close()
        except Exception:  # noqa: BLE001
            pass
        if not args.keep:
            shutil.rmtree(tmp, ignore_errors=True)
        else:
            print("临时目录保留：%s" % tmp)

    ok = rec.summary()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
