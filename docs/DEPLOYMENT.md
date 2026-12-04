# 本机部署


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


## 测试环境

先在虚拟环境所在目录执行 `.\.venv\Scripts\Activate.ps1`，然后执行 `python -m pip install -r requirements-dev.txt`。在`backend/`执行 `python run_checks.py`。

使用至少 32 个字符的随机 JWT 签名密钥。服务地址为 http://127.0.0.1:8000/docs ，前端开发服务器默认 5173。前端连接失败时检查 Vite 代理和后端端口。
