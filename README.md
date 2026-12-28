# 20915 · visitdesk 跨端适配（B5 跨端适配 · FastAPI + React · 中等）

FastAPI + React 18（本地 vendor，离线可跑）三栏访客预约台 → 改造成跨端可用，并修掉分页错位 / 缺错误态 / 提交不幂等。

## 目录
- `01_requirement/需求说明.md` — 任务说明 + AC 逐条对照
- `02_starter/` — 初始 workspace（带 6 处缺陷）
- `03_reference/{tree,patches,alt1}` — 参考解、6 个修复补丁、另一种正确实现
- `04_verifier/{verifier.py,rubric.md}` — 30 条断言验收器 + 判据表
- `mutants/m1..m6.diff` — 反向撤销每个修复的变异体（用于证明判据不空过）
- `variants/alt1/` — 等价实现
- `05_license/来源说明.md` — 来源与授权
- `evidence/` — 四态与变异体实跑原始输出
- `verify_sources.py` / `source-manifest.json` — 来源清单校验

## 一键复跑
```bash
python3 04_verifier/verifier.py --target 03_reference/tree   # 30/30, exit 0
```
