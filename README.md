# 会议室预约 Agent

[![回归测试](https://github.com/qazwsxedcnetizen/meeting-room-reservation-agent/actions/workflows/regression.yml/badge.svg?branch=audit%2Fportfolio-20261201)](https://github.com/qazwsxedcnetizen/meeting-room-reservation-agent/actions/workflows/regression.yml)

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

日期表达受解析规则限制。检索评测只覆盖仓库 Markdown 小节；后续要补充真实提问、向量检索与生成答案评测。SQLite 并发验证覆盖两人竞争一个时段，更高负载和 MySQL 隔离级别需要另测。

[接口说明](docs/API.md) · [架构](docs/ARCHITECTURE.md) · [实际测试](docs/TEST_REPORT.md) · [审查记录](docs/AUDIT_REPORT.md) · [变更记录](CHANGELOG.md)
