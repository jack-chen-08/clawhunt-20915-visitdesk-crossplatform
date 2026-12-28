# 20915 验收判据 · visitdesk 跨端适配（对应 AC 对照表）

| 编号 | 断言（verifier 逐条实跑） | 对应 AC |
|---|---|---|
| P01 | 包内无母本旧域名词残留（改名彻底） | AC1/AC5 |
| P02 | 前端无外网 / CDN 引用（离线可跑） | AC2 |
| P03 | index.html 引用的本地静态资源均 200 取回 | AC2 |
| A01 | 健康检查 200 且报 36 条种子数据 | AC2 |
| A02 | 列表接口字段齐、total=36、total_pages=5、首页 8 条 | AC2 |
| A03 | 单条详情 200；不存在返回 404 JSON 带 detail | AC2 |
| D01 | 页码 1 基：page=1 取到第 1..8 条 | AC3 |
| D02 | page=2 首条为第 9 条且与 page=1 无重叠 | AC3 |
| D03 | 越界页码返回空列表、total 不变、不 500 | AC3 |
| D04 | UI 下一页后首行编号为第 9 条（1 基对位） | AC3 |
| D05 | UI 末页非空（4 条）且下一页禁用 | AC3 |
| G02 | page_size 参数生效（4 条/页 → 9 页） | AC3 |
| G01 | 新建记录 id 形如 V-nnnn、status 默认 pending | AC2 |
| B00 | 宽屏首屏无未捕获 JS 错误 | AC3 |
| B01 | 宽屏 1280x800 无横向溢出 | AC3 |
| B02 | 宽屏三栏并排且都在视口内 | AC3 |
| B03 | 宽屏首页 8 行、首行编号为第 1 条 | AC3 |
| B04 | 宽屏工具栏按钮全部在视口内 | AC3 |
| B05 | 点首行后详情面板显示该行编号 | AC3 |
| C01 | viewport meta 存在且含 width=device-width | AC3 |
| C02 | 窄屏 390x844 无横向溢出（scrollWidth<=innerWidth） | AC3 |
| C03 | 窄屏三栏改堆叠（列数下降）且全部落在视口内 | AC3 |
| C04 | 窄屏工具栏按钮 bounding_box 全在视口内 | AC3 |
| C05 | 存在响应式断点机制（matchMedia/@media/innerWidth 比较） | AC3 |
| E01 | 畸形请求体返回 4xx JSON 信封（含 detail），不 500 | AC3 |
| E02 | 接口 500 时页面出现可读错误态文案（非空白） | AC3 |
| E03 | 错误态可恢复：重试按钮存在且点击后列表回来 | AC3 |
| F01 | 同 Idempotency-Key 两次 POST 只落 1 条且返回同 id | AC3 |
| F02 | UI 快速双击提交只新增 1 条（幂等） | AC3 |
| F03 | 缺必填字段被 4xx 拒绝且不落库 | AC3 |

合计 30 条断言，判据全部为可复现数值/状态检查（HTTP 码、JSON 字段、bounding_box 坐标、scrollWidth/innerWidth），不含主观判断。

**AC4 双向性证据**：`03_reference/alt1`（另一种正确实现）30/30 通过；`mutants/m1..m6` 各自反向撤销一项修复后均失败（29/30 或更低），详见 `evidence/mutant_matrix.md`。
**AC5**：见 `05_license/来源说明.md` 与 `PROVENANCE.md` / `source-manifest.json`。
