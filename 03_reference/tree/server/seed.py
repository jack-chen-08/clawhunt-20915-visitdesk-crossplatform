"""固定种子：重建 data/visits.json（36 条合成预约单，无真实个人信息）。

用法：
  python3 server/seed.py              # 覆盖 data/visits.json
  python3 server/seed.py --out /tmp/x.json
"""
import argparse
import json
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_OUT = os.path.join(HERE, "data", "visits.json")

VISITORS = [
    "周敏", "李国栋", "陈晓岚", "吴柏舟", "赵一鸣", "孙倩",
    "郑浩然", "冯丽", "许文强", "何可欣", "邓超", "曹颖",
]
COMPANIES = ["晨光物联", "恒昌精密", "南方测绘", "蓝湾智造", "凯特安防", "拓元环境"]
HOSTS = [("沈兰", "行政部"), ("罗斌", "研发部"), ("韦敏", "安保部"), ("钱昊", "物业部")]
GATES = ["北门", "东门", "南门", "装卸区"]
PURPOSES = ["设备巡检", "商务洽谈", "面试", "送货", "培训", "参观"]
STATUS_CYCLE = ["pending", "approved", "pending", "done", "rejected"]
COUNT = 36


def build():
    rows = []
    for i in range(COUNT):
        host, dept = HOSTS[(i // 2) % len(HOSTS)]
        day = 28 + (i // 4)
        hour = 8 + (i % 9)
        minute = (i * 7) % 60
        rows.append(
            {
                "id": "V-%04d" % (i + 1),
                "visitor": VISITORS[i % len(VISITORS)],
                "company": COMPANIES[i % len(COMPANIES)],
                "host": host,
                "dept": dept,
                "visit_at": "2026-12-%02d %02d:%02d" % (day, hour, minute),
                "gate": GATES[i % len(GATES)],
                "purpose": PURPOSES[i % len(PURPOSES)],
                "status": STATUS_CYCLE[i % len(STATUS_CYCLE)],
            }
        )
    return {
        "meta": {"seeded": "2026-12-28", "count": len(rows), "synthetic": True},
        "idempotency": {},
        "visits": rows,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=DEFAULT_OUT)
    args = ap.parse_args()
    doc = build()
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print("seeded %d records -> %s" % (len(doc["visits"]), args.out))


if __name__ == "__main__":
    main()
