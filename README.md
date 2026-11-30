# 会议室预约 Agent

我在课程预约系统的基础上，把查询会议室的聊天助手接到了真实预约流程。登录后，在「会议室 AI 助手」输入“明天下午三点，4 个人开会，开一小时”，页面会展示房间、日期和时间。回复“确认”才写入预约；也可以回复“换一间”或“算了”。

## 在本机启动

后端使用 FastAPI、SQLAlchemy 和 SQLite，前端使用 Vue 3 和 Vite。我使用 Python 3.13 验证了基础业务和预约对话。以下命令在 PowerShell 中执行。

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python -c "from pathlib import Path; import secrets; p=Path('.env'); p.write_text(p.read_text().replace('JWT_SECRET_KEY=\n','JWT_SECRET_KEY='+secrets.token_hex(32)+'\n'))"
.\.venv\Scripts\python -m scripts.seed
.\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

另开终端，在仓库的 `frontend` 目录执行 `npm ci` 和 `npm run dev`，打开终端显示的本机地址。用于本地演示的账号是 `student` 和 `admin`，初始化密码均为 `123456`。这些演示账号仅供本机学习环境使用。

常用中文预约表达由后端解析，查房和确认都可以离线演示。原有通用模型对话需在后端的 `.env` 中配置兼容的模型地址、名称和密钥。知识库检索另需可选依赖。

## 复现验收

在后端虚拟环境安装 `pip install httpx==0.28.1`。保持通用模型密钥为空，在 `backend` 运行 `python -m scripts.smoke_test` 和 `python -m scripts.test_booking_chat`。两个脚本各自使用测试数据库。前端使用 `npm run build` 检查构建。

我的实现取舍和测试结果见 [开发报告](开发报告.md)。
