"""verifier 公共件：结果记录、HTTP 调用、起服、浏览器与几何测量。

断言全部走「可测量」的口径（状态码、字段值、scrollWidth/innerWidth、元素矩形、
行数差），不要求实现用某种写法。
"""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request


class Recorder:
    """记录每条断言的结果；guard 兜住异常，避免一条断言崩掉整轮。"""

    def __init__(self):
        self.results = []

    def check(self, cid, name, ok, detail=""):
        self.results.append({"id": cid, "name": name, "ok": bool(ok), "detail": detail})
        print("%s %s %s  [%s]" % ("PASS" if ok else "FAIL", cid, name, detail), flush=True)
        return bool(ok)

    def guard(self, cid, name, fn):
        try:
            ok, detail = fn()
        except Exception as exc:  # noqa: BLE001
            ok, detail = False, "断言异常: %s: %s" % (type(exc).__name__, exc)
        return self.check(cid, name, ok, detail)

    def failed(self):
        return [r for r in self.results if not r["ok"]]

    def summary(self, json_path=None):
        bad = self.failed()
        print("")
        if bad:
            print("失败项：")
            for r in bad:
                print("  - %s %s [%s]" % (r["id"], r["name"], r["detail"]))
            print("")
        print("%d passed / %d failed" % (len(self.results) - len(bad), len(bad)))
        if json_path:
            with open(json_path, "w", encoding="utf-8") as fh:
                json.dump(
                    {
                        "total": len(self.results),
                        "passed": len(self.results) - len(bad),
                        "failed": len(bad),
                        "results": self.results,
                    },
                    fh,
                    ensure_ascii=False,
                    indent=2,
                )
        return not bad


def http(method, url, body=None, headers=None, raw=None, timeout=15):
    """返回 (status, text)。4xx/5xx 不抛异常，由断言判断。"""
    hdrs = dict(headers or {})
    data = None
    if raw is not None:
        data = raw.encode("utf-8") if isinstance(raw, str) else raw
    elif body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")


def as_json(text):
    try:
        return json.loads(text)
    except Exception:  # noqa: BLE001
        return None


def free_port():
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


def start_server(root, port, data_path, log_path):
    """在 root 下起 uvicorn（server.app:app），返回进程句柄。"""
    env = dict(os.environ)
    env["VISITDESK_DATA"] = data_path
    env["PYTHONUNBUFFERED"] = "1"
    log = open(log_path, "wb")
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "server.app:app", "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning"],
        cwd=root,
        env=env,
        stdout=log,
        stderr=subprocess.STDOUT,
    )
    base = "http://127.0.0.1:%d" % port
    deadline = time.time() + 30
    while time.time() < deadline:
        if proc.poll() is not None:
            break
        try:
            status, _text = http("GET", base + "/api/health", timeout=2)
            if status == 200:
                return proc, base, log
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.3)
    proc.kill()
    raise RuntimeError("服务未在 30s 内就绪（日志见 %s）" % log_path)


def find_chromium():
    """已装 playwright chromium 的可执行路径（离线环境用）。"""
    home = os.path.expanduser("~")
    base = os.path.join(home, ".cache", "ms-playwright")
    candidates = []
    if os.path.isdir(base):
        for name in sorted(os.listdir(base), reverse=True):
            for rel in ("chrome-linux/chrome", "chrome-linux/headless_shell", "chrome-linux64/chrome"):
                p = os.path.join(base, name, rel)
                if os.path.exists(p):
                    candidates.append(p)
    return candidates[0] if candidates else None


def launch_browser():
    from playwright.sync_api import sync_playwright

    pw = sync_playwright().start()
    try:
        browser = pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    except Exception:  # noqa: BLE001
        exe = find_chromium()
        if not exe:
            pw.stop()
            raise
        browser = pw.chromium.launch(executable_path=exe, args=["--no-sandbox", "--disable-dev-shm-usage"])
    return pw, browser


def metrics(page):
    return page.evaluate(
        """() => ({
            scrollWidth: document.documentElement.scrollWidth,
            clientWidth: document.documentElement.clientWidth,
            innerWidth: window.innerWidth,
            innerHeight: window.innerHeight
        })"""
    )


def rects(page, selector):
    return page.evaluate(
        """(sel) => Array.from(document.querySelectorAll(sel)).map((el) => {
            const r = el.getBoundingClientRect();
            return {x: r.left, y: r.top, w: r.width, h: r.height, right: r.right};
        })""",
        selector,
    )


def distinct_lefts(rects_list, tol=8.0):
    xs = sorted(round(r["x"], 1) for r in rects_list)
    out = []
    for x in xs:
        if not out or abs(x - out[-1]) > tol:
            out.append(x)
    return out


def row_ids(page):
    return page.eval_on_selector_all('[data-testid="visit-id"]', "els => els.map(e => e.textContent.trim())")


def reset_scroll(page):
    page.evaluate("() => window.scrollTo(0, 0)")
