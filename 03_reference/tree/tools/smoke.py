"""起服冒烟：/api/health + /api/visits 两条既有接口（离线可跑）。

用法：python3 tools/smoke.py
"""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def get(url):
    with urllib.request.urlopen(url, timeout=10) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def main():
    port = free_port()
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "server.app:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=HERE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    passed = failed = 0
    try:
        base = "http://127.0.0.1:%d" % port
        ok = False
        for _ in range(90):
            try:
                get(base + "/api/health")
                ok = True
                break
            except Exception:
                time.sleep(0.2)
        checks = []
        if not ok:
            checks.append(("健康检查可达", False, "服务未起来"))
        else:
            code, health = get(base + "/api/health")
            checks.append(("健康检查可达", code == 200, "http %s" % code))
            checks.append(("健康检查报记录数 36", health.get("records") == 36, "records=%s" % health.get("records")))
            code, page = get(base + "/api/visits?page=1&page_size=8")
            checks.append(("列表接口 200", code == 200, "http %s" % code))
            checks.append(("首页返回 8 条且 total=36",
                           len(page.get("items", [])) == 8 and page.get("total") == 36,
                           "items=%d total=%s" % (len(page.get("items", [])), page.get("total"))))
        for name, cond, note in checks:
            print(("PASS " if cond else "FAIL ") + name + "  [" + note + "]")
            if cond:
                passed += 1
            else:
                failed += 1
        print("%d passed / %d failed" % (passed, failed))
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
