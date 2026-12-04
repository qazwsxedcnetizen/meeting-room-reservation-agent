# 代码审查与整改

对照基线 `4386a38afd546f6f9006f2346414654f0b0498d3`。我检查了入口、配置、数据库访问、流式响应和核心流程，用测试库复核了结果。

| 优先级 | 核心位置 | 问题与处理 | 验证 |
|---|---|---|---|
| P0 | backend/app/api/files.py、common/upload_limit.py | 以前按后缀及声明大小处理。现以实际字节为准，临时目录外置，验证格式后原子发布；文件名由服务器生成。 | test_upload、smoke_test |
| P0 | backend/app/api/ai.py | 原始异常可能进入 SSE。现在按异常类别映射错误码，在日志与响应记录同一追踪号。 | test_stream_failures |
| P1 | backend/app/services/agent_service.py | 流式模型访问改为异步迭代，请求上下文负责关闭连接；将构建检索上下文移至工作线程。 | 离线错误协议回归；真实上游压测待做 |
| P1 | backend/app/config.py | 示例配置允许空 JWT 签名密钥，现要求至少 32 字符。 | 本机启动及登录 |
| P2 | backend/app/services/lexical.py、backend/evaluation | 增加可追溯到文档小节的离线检索及评测集。 | 30 题基线 |

## 仍需验证

日期表达受解析规则限制。检索评测只覆盖仓库 Markdown 小节；后续要补充真实提问、向量检索与生成答案评测。SQLite 并发验证覆盖两人竞争一个时段，更高负载和 MySQL 隔离级别需要另测。 当前附件持有 URL 即可读取，涉及私密文件时需补充下载授权。格式校验无法替代内容安全扫描。

## 代码定位与版本对照

- 基线 [`backend/app/api/files.py:32`](https://github.com/qazwsxedcnetizen/meeting-room-reservation-agent/blob/4386a38afd546f6f9006f2346414654f0b0498d3/backend/app/api/files.py#L32)　`if file.size and file.size > MAX_FILE_SIZE:`
- 整改 [`backend/app/api/files.py:62`](https://github.com/qazwsxedcnetizen/meeting-room-reservation-agent/blob/audit/portfolio-20261201/backend/app/api/files.py#L62)　`while chunk := file.file.read(256 * 1024):`
- 基线 [`backend/app/api/ai.py:96`](https://github.com/qazwsxedcnetizen/meeting-room-reservation-agent/blob/4386a38afd546f6f9006f2346414654f0b0498d3/backend/app/api/ai.py#L96)　`except Exception as exc:`
- 整改 [`backend/app/api/ai.py:103`](https://github.com/qazwsxedcnetizen/meeting-room-reservation-agent/blob/audit/portfolio-20261201/backend/app/api/ai.py#L103)　`logging.getLogger(__name__).error("chat failed ref=%s type=%s", ref, type(exc).__name__)`
- 基线 [`backend/app/services/agent_service.py:172`](https://github.com/qazwsxedcnetizen/meeting-room-reservation-agent/blob/4386a38afd546f6f9006f2346414654f0b0498d3/backend/app/services/agent_service.py#L172)　`stream = get_client().chat.completions.create(`
- 整改 [`backend/app/services/agent_service.py:177`](https://github.com/qazwsxedcnetizen/meeting-room-reservation-agent/blob/audit/portfolio-20261201/backend/app/services/agent_service.py#L177)　`async with AsyncOpenAI(api_key=settings.LLM_API_KEY, base_url=settings.LLM_BASE_URL, timeout=45, max_retries=1) as client:`
