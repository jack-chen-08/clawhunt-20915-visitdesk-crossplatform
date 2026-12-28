"""visits.json 读写：单进程写锁 + 原子落盘。

数据文件路径优先取环境变量 VISITDESK_DATA（验收时指向副本，避免动到仓库内数据），
否则用项目内 data/visits.json。
"""
import json
import os
import threading
from contextlib import contextmanager

_LOCK = threading.RLock()
_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_PATH = os.path.join(_HERE, "data", "visits.json")


def data_path() -> str:
    return os.environ.get("VISITDESK_DATA") or DEFAULT_PATH


@contextmanager
def locked():
    """整段读改写的互斥锁（RLock，可重入）。"""
    with _LOCK:
        yield


def load() -> dict:
    with _LOCK:
        with open(data_path(), "r", encoding="utf-8") as fh:
            return json.load(fh)


def save(doc: dict) -> None:
    with _LOCK:
        path = data_path()
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        os.replace(tmp, path)
