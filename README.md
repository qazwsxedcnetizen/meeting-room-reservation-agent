# 会议室预约 Agent

[![回归测试](https://github.com/qazwsxedcnetizen/meeting-room-reservation-agent/actions/workflows/regression.yml/badge.svg?branch=main)](https://github.com/qazwsxedcnetizen/meeting-room-reservation-agent/actions/workflows/regression.yml)

我把会议室查询和实际预约接进了同一个聊天窗口。员工用一句话给出时间和人数，系统从数据库里找空房。只有员工确认方案后，系统才用登录账号提交待审核的预约。

> 远程克隆后的本地演示，2026-12-02，初始化测试账号 student。
>
> 我：明天下午三点，4 个人开会，开一小时
>
> 系统：B205 小会议室（8 座），2026-12-03 15:00–16:00，共 4 人。
>
> 我：确认
>
> 系统：已提交 B205 小会议室，2026-12-03 15:00–16:00。预约编号 1，状态：待审核。

![测试账号在浏览器中确认预约](docs/booking.png)

## Docker Compose 本机演示

在仓库根目录用 PowerShell 启动，需要 Docker Compose v2 或更高版本。首次构建需要联网。

~~~powershell
$env:JWT_SECRET_KEY = python -c "import secrets; print(secrets.token_hex(32))"
docker compose up --build -d --wait
~~~

访问 http://127.0.0.1:8080 ，示例员工 student、管理员 admin，密码均为 123456。仅在本机使用。容器默认关闭外部模型调用，规则预约无需密钥。数据与附件分别保存在命名卷。用 `docker compose down` 停止并保留数据。更换 JWT 密钥会使旧登录失效。Nginx 反代 API 和附件，关闭 SSE 缓冲，后端端口不映射到宿主机。

### 在线构建验收

2026-12-23 在 WSL Ubuntu 和 Docker Compose 上从官方源拉取基础镜像，执行无缓存构建。Node 22 容器内执行 npm ci、npm run build，Python 3.13 容器联网安装依赖，Nginx 提供页面并反向代理到 FastAPI。两容器均通过健康检查。实测首页、员工登录和聊天预约预览成功。未使用预先构建的 dist 或宿主机离线安装包。

在新的演示环境上复测，用以下命令替代上面的启动命令。脚本会生成一份 15 分钟有效的方案，不会确认或写入正式预约。仅使用空白演示库，明天下午 15 点需要有空房。

~~~powershell
$env:JWT_SECRET_KEY = python -c "import secrets; print(secrets.token_hex(32))"
docker compose build --no-cache
docker compose up --no-build -d --wait
python smoke_compose.py
docker compose down
~~~

设置了其他 WEB_PORT 时，给脚本传入相同的 --port。镜像源超时时可先分别运行 docker pull node:22-alpine、docker pull nginx:alpine 和 docker pull python:3.13-slim，确认网络恢复后再构建。

## 并发确认与重复提交

在 backend 目录安装开发依赖后运行下列命令。每次独立建临时 SQLite 文件，创建 50 个用户并签发测试 JWT。预先分别拿到同一时段 B205 的不同预约方案，再同时请求确认。每轮核对成功账号、会议室、时段、待审核状态和总行数，并重放一次成功请求。出现 HTTP 错误或未知回复直接判失败。

~~~bash
python -m scripts.benchmark_booking --users 50 --rounds 3
~~~

| 同时确认用户数 | 轮次 | 新增预约 | 冲突提示 | 超订 | 平均耗时 | P95 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 50 | 3 | 3 | 147/147 | 0 | 303.87 ms | 741.85 ms |

Windows / Python 3.13，HTTPX ASGI 进程内实测。计时仅含 150 次确认，不含网络、登录、预生成方案和重放。P95 取升序第 143 项。每轮更换日期。该结果只描述本次并发场景。常规回归还会执行 8 人竞争一轮。

## 规则和本地模型的解析对比

先启动兼容 OpenAI 的本地服务，再从 backend 运行以下脚本。固定当前时间，预热一次后逐条处理同一组 6 条预约。比较人数、日期、起止时间四个字段的严格匹配，不写库。

~~~bash
python -m scripts.benchmark_route --model qwen-lab --port 11434
~~~

| 解析器 | 四字段全对 | 单请求平均耗时 | 总 Token |
| --- | ---: | ---: | ---: |
| 本地规则 | 6/6 | 0.0294 ms | 0 |
| Qwen2.5-0.5B-Instruct，llama.cpp CPU，4 线程 | 0/6 | 652.24 ms | 731 |

这 6 条均在规则支持范围内。模型使用零样本提示，3 条未生成可解析的 JSON，另 3 条字段结构或数值错误。规则走进程内函数，模型含本机 HTTP 开销。此样本免去 731 个输入与输出 Token，不能换算为线上费用或一般请求的节省比例。

## 实现与目录

预约主链使用受限的中文时间解析。系统优先选择容量最小且能容纳参会者的开放房间，用半开区间判断时段重叠。方案绑定用户并保留 15 分钟。SQLite 用 BEGIN IMMEDIATE 串行化预约写事务，在事务内重新查询可用性、写预约并更新方案状态。通用问答独立使用 OpenAI 兼容服务，最多三轮工具循环。

**后端**　`backend/app/api/` 处理请求，`services/` 实现查房、确认和检索，`models/` 定义数据表。

**界面与测试**　`frontend/src/` 为 Vue 页面，`backend/scripts/` 为初始化与业务测试，`backend/evaluation/` 为检索评测集和计分程序。

```mermaid
flowchart LR
  UI[Vue 3 / Vite] --> API[FastAPI + JWT]
  API --> B[预约服务]
  B --> DB[(SQLAlchemy / SQLite)]
  API --> A[通用模型对话]
  A --> R[规则文档检索]
  A --> Q[会议室与设备只读工具]
  Q --> DB
```

## 业务流程

```mermaid
flowchart TD
  A[人数与时段] --> B[按开放状态、容量和冲突筛选]
  B --> C[保存限时方案]
  C -->|取消| D[结束]
  C -->|确认| E[检查账号并锁定写事务]
  E -->|仍可用| F[写预约、标记方案、提交]
  E -->|已冲突| B
```

## 在本机复现

按[安装与启动说明](docs/DEPLOYMENT.md)创建虚拟环境并完成配置。初始化数据库后，分别启动后端 Uvicorn 和前端 Vite。 安装开发依赖后执行 `python run_checks.py`。18 项基础检查、预约对话及并发场景、3 项附件测试和 1 项覆盖四类错误的 SSE 测试通过。后端行覆盖率 66%。

日期表达受解析规则限制。检索评测只覆盖仓库 Markdown 小节；后续要补充真实提问、向量检索与生成答案评测。跨进程或其他数据库的事务隔离需要单独验证。

[接口说明](docs/API.md) · [架构](docs/ARCHITECTURE.md) · [实际测试](docs/TEST_REPORT.md) · [审查记录](docs/AUDIT_REPORT.md) · [变更记录](CHANGELOG.md)
