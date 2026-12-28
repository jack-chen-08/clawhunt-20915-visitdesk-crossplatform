# RUN_LOG · 20915 visitdesk 跨端适配

## 1. 取材
- 母本：本团队自建 `batch46/kit_21148`（自有资产），换皮为「园区访客预约台 visitdesk」。
- 场景改写：字段/接口/前端文案全量改名；`04_verifier` 的 P01 断言校验旧母本词残留为 0。

## 2. 六处缺陷（初始 workspace 带病）
viewport meta 缺失 / 三栏无断点 / 工具栏窄屏溢出 / 分页 0 基错位 / 500 无错误态 / 提交不幂等。

## 3. 验收器
`04_verifier/verifier.py --target <dir>`，30 条断言（P 包卫生 3、A 接口 3、D 分页 5、G 参数/字段 2、B 宽屏交互 6、C 窄屏几何 5、E 错误态 3、F 幂等 3），全部为 HTTP 码 / JSON 字段 / bounding_box / scrollWidth 数值检查。
判据与 AC 对照见 `04_verifier/rubric.md`。

## 4. 四态 + 变异体实跑（2026-12-28，本机重跑）
| 目标 | PASS | FAIL | 结果 |
|---|---|---|---|
| mutant_matrix | 0 | 0 | exit=1 |
| alt1 | 30 | 0 | exit=0 |
| m1 | 29 | 1 | exit=1 |
| m2 | 26 | 4 | exit=1 |
| m3 | 29 | 1 | exit=1 |
| m4 | 23 | 7 | exit=1 |
| m5 | 28 | 2 | exit=1 |
| m6 | 28 | 2 | exit=1 |
| reference | 30 | 0 | exit=0 |
| starter | 14 | 16 | exit=1 |

变异体 m1..m6 = 参考解上反向应用对应修复补丁（`patch -R -p1`），各自至少掉 1 条断言。

## 5. 复跑命令
```bash
cd pkg
python3 04_verifier/verifier.py --target 02_starter          # exit 1
python3 04_verifier/verifier.py --target 03_reference/tree    # exit 0, 30/30
python3 04_verifier/verifier.py --target variants/alt1        # exit 0, 30/30
python3 verify_sources.py                                     # checked=N bad=0
```

## 6. 来源校验
`python3 verify_sources.py` → 全部 sha256 一致，bad=0。
