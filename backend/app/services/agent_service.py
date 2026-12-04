"""会议室 AI 助手：系统提示词 + RAG 检索 + 工具调用。

这里用的是「手写工具循环」的写法，只依赖 openai 这一个库。
第 24 节讲的 LangGraph 版本（StateGraph + ToolNode）在 sections 里有完整代码，
两者思路一样，只是让框架帮忙管状态流转。
"""

import json
import asyncio

from openai import AsyncOpenAI, OpenAI
from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.config import settings
from app.services.agent_tools import TOOL_LABELS, TOOLS, run_tool

_client: OpenAI | None = None


def get_client() -> OpenAI:
    """延迟创建客户端。

    直接写在模块顶层的话，没配 API Key 时 import 就会炸，
    连带整个业务系统都起不来。
    """
    global _client
    if _client is None:
        if not settings.LLM_API_KEY:
            raise BusinessException(
                message="还没有配置 LLM_API_KEY，请在 .env 里补上大模型的 Key"
            )
        _client = OpenAI(
            api_key=settings.LLM_API_KEY,
            base_url=settings.LLM_BASE_URL,
        )
    return _client

# 注意 role 是 system，不是 assistant
SYSTEM_PROMPT = """你是「会议室预约系统」的 AI 助手，负责帮员工查询会议室、设备和预约规则。

规则：
1. 涉及会议室开放情况、设备清单时，必须调用工具查询真实数据，不要凭空编造。
2. 预约状态：0 待审核、1 已通过、2 已拒绝、3 已取消。
3. 本人只能取消待审核的预约；已通过、已拒绝、已取消的预约不能取消。
4. 同一个会议室或同一台设备，同一时间段只能有一条待审核/已通过的预约。
5. 回答用简体中文，简洁清楚，可以用 Markdown 列表。
6. 查不到的信息就直说查不到，不要猜。"""

MAX_TOOL_ROUNDS = 3


def _rag_context(query: str) -> str:
    """检索知识库，把命中的片段拼成上下文。知识库没装好就安静地跳过"""
    try:
        from app.services import kb_service

        hits = kb_service.search(query)
    except ImportError:
        from app.services.lexical import retrieve
        hits = [f"[{file} / {title}] {body}" for _, file, title, body in retrieve(query)]
    except Exception:
        import logging
        logging.getLogger(__name__).warning("vector retrieval unavailable")
        return ""

    if not hits:
        return ""

    text = "\n\n---\n\n".join(hits)
    return f"\n\n以下是知识库中可能相关的内容，供参考：\n{text}"


def build_messages(history: list[dict], query: str = "") -> list[dict]:
    """组装发给大模型的消息列表"""
    system_content = SYSTEM_PROMPT

    if query:
        system_content += _rag_context(query)

    messages: list[dict] = [{"role": "system", "content": system_content}]

    for item in history:
        role = item.get("role")
        if role not in ("user", "assistant"):
            continue  # 历史里只保留用户和助手的发言
        content = item.get("content") or ""
        if not content.strip():
            continue
        messages.append({"role": role, "content": content})

    return messages


def chat(db: Session, history: list[dict]) -> str:
    """非流式对话：带工具循环，一次返回完整回答"""
    query = next(
        (m["content"] for m in reversed(history) if m.get("role") == "user"), ""
    )
    messages = build_messages(history, query)

    for _ in range(MAX_TOOL_ROUNDS):
        response = get_client().chat.completions.create(
            model=settings.LLM_MODEL,
            messages=messages,
            tools=TOOLS,
            temperature=0.3,
        )
        message = response.choices[0].message

        if not message.tool_calls:
            return message.content or ""

        # 把「我要调工具」这一步也记进对话
        messages.append(message.model_dump(exclude_none=True))

        for tool_call in message.tool_calls:
            result = run_tool(
                tool_call.function.name, tool_call.function.arguments, db
            )
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result,
                }
            )

    # 用完 3 轮工具还没收敛，最后强制它直接回答
    final = get_client().chat.completions.create(
        model=settings.LLM_MODEL,
        messages=messages,
        tools=TOOLS,
        tool_choice="none",
        temperature=0.3,
    )
    return final.choices[0].message.content or ""


def _tool_output_preview(raw: str, limit: int = 80) -> str:
    """工具返回的 JSON 太长，前端只显示个摘要"""
    try:
        data = json.loads(raw)
        if isinstance(data, list):
            text = f"查到 {len(data)} 条记录"
        elif isinstance(data, dict):
            if "error" in data:
                text = str(data["error"])
            elif "total" in data:
                text = f"查到 {data['total']} 条记录"
            else:
                text = json.dumps(data, ensure_ascii=False)
        else:
            text = str(data)
    except Exception:
        text = raw

    return text if len(text) <= limit else text[:limit] + "…"


async def stream_agent(db: Session, history: list[dict]):
    """流式对话：边生成边把事件 yield 出去

    yield 出去的元组是 (事件类型, 数据)：
      token      -> 正文增量
      tool_start -> {"name": ..., "label": ...}
      tool_end   -> {"name": ..., "preview": ...}
      done       -> 完整回答
    """
    query = next(
        (m["content"] for m in reversed(history) if m.get("role") == "user"), ""
    )
    messages = await asyncio.to_thread(build_messages, history, query)
    if not settings.LLM_API_KEY:
        raise BusinessException(message="缺少 LLM_API_KEY")

    async with AsyncOpenAI(api_key=settings.LLM_API_KEY, base_url=settings.LLM_BASE_URL, timeout=45, max_retries=1) as client:
        full_text = ""

        for _ in range(MAX_TOOL_ROUNDS):
            stream = await client.chat.completions.create(
                model=settings.LLM_MODEL,
                messages=messages,
                tools=TOOLS,
                temperature=0.3,
                stream=True,
            )

            content_parts: list[str] = []
            tool_calls: dict[int, dict] = {}

            async with stream:
                async for chunk in stream:
                    if not chunk.choices:
                        continue
                    delta = chunk.choices[0].delta

                    if delta.content:
                        content_parts.append(delta.content)
                        full_text += delta.content
                        yield ("token", delta.content)

                    if delta.tool_calls:
                        for tc in delta.tool_calls:
                            slot = tool_calls.setdefault(
                                tc.index, {"id": "", "name": "", "arguments": ""}
                            )
                            if tc.id:
                                slot["id"] = tc.id
                            if tc.function:
                                if tc.function.name:
                                    slot["name"] += tc.function.name
                                if tc.function.arguments:
                                    slot["arguments"] += tc.function.arguments

            if not tool_calls:
                yield ("done", full_text)
                return

            # 把这一轮的工具调用记进上下文，然后逐个执行
            messages.append(
                {
                    "role": "assistant",
                    "content": "".join(content_parts),
                    "tool_calls": [
                        {
                            "id": slot["id"],
                            "type": "function",
                            "function": {
                                "name": slot["name"],
                                "arguments": slot["arguments"],
                            },
                        }
                        for slot in tool_calls.values()
                    ],
                }
            )

            for slot in tool_calls.values():
                name = slot["name"]
                yield ("tool_start", {"name": name, "label": TOOL_LABELS.get(name, name)})

                result = run_tool(name, slot["arguments"], db)
                yield (
                    "tool_end",
                    {"name": name, "preview": _tool_output_preview(result)},
                )

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": slot["id"],
                        "content": result,
                    }
                )

        # 轮数用完，强制收尾
        final = await client.chat.completions.create(
            model=settings.LLM_MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="none",
            temperature=0.3,
            stream=True,
        )
        async with final:
            async for chunk in final:
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta
                if delta.content:
                    full_text += delta.content
                    yield ("token", delta.content)

        yield ("done", full_text)
