# 园区访客预约台 visitdesk · 初始 workspace

FastAPI 后端 + React 18 前端（免构建，React UMD 已随包 vendored，无外网、无 CDN 也能跑）。

## 启动

```bash
python3 -m pip install -r requirements.txt      # fastapi==0.166.0 / uvicorn==0.56.0
python3 -m uvicorn server.app:app --port 4315    # 后端 + 静态前端（同源，无跨域）
# 浏览器打开 http://127.0.0.1:4315/
```

数据：`data/visits.json`（36 条合成预约单）。重置：`python3 server/seed.py`。
换数据文件副本：`VISITDESK_DATA=/tmp/visits.json python3 -m uvicorn server.app:app --port 4315`。
冒烟：`python3 tools/smoke.py`（应 4 passed / 0 failed）。

## 目录

```
server/app.py        FastAPI 路由 + 静态前端托管
server/visits.py     筛选 / 分页 / 新建 业务
server/store.py      visits.json 读写（单进程写锁 + 原子落盘）
server/seed.py       固定种子
web/index.html       入口页（加载 vendor/ 与 src/）
web/vendor/          react 18.3.1 / react-dom 18.3.1（MIT，随包）
web/src/*.js         页面与组件（React.createElement 写法，无 JSX、无构建步骤）
web/css/app.css      样式
tools/smoke.py       起服冒烟
```

## 已知待修（见 01_requirement/需求说明.md）

跨端适配：窄屏（390×844）与宽屏（1280×800）要同时可用；另有分页对位、错误态、
提交幂等等验收项。
