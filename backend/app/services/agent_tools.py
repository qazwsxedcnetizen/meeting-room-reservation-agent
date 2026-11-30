"""Agent 可以调用的工具。

工具 = 一个函数 + 一段给大模型看的说明书（JSON Schema）。
大模型只会“说要调哪个工具、参数是什么”，真正干活的是 run_tool。
"""

import json

from sqlalchemy.orm import Session

from app.models.equipment import Equipment
from app.models.lab import Lab

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_open_labs",
            "description": "查询当前开放的会议室，可按名称或位置模糊搜索。用户问“有哪些会议室”“XX 会议室在哪”时调用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "keywords": {
                        "type": "string",
                        "description": "会议室名称或位置的关键词，例如“计算机”“三楼”。不传则返回全部开放会议室。",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "最多返回几条，默认 10 条，最多 20 条。",
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_lab_equipments",
            "description": "查询某个会议室里的设备清单、数量和是否可用。用户问“XX 会议室有哪些设备”“有没有显微镜”时调用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "lab_name": {
                        "type": "string",
                        "description": "会议室名称，支持部分匹配，例如“计算机会议室”。",
                    },
                    "keywords": {
                        "type": "string",
                        "description": "设备名称关键词，例如“显微镜”“示波器”。",
                    },
                },
                "required": ["lab_name"],
            },
        },
    },
]

# 前端展示“正在调用工具”时的中文名
TOOL_LABELS = {
    "list_open_labs": "查询开放会议室",
    "list_lab_equipments": "查询会议室设备",
}

STATUS_TEXT = {0: "停用", 1: "正常"}


def _list_open_labs(db: Session, keywords: str | None = None, limit: int = 10):
    limit = max(1, min(int(limit or 10), 20))

    query = db.query(Lab).filter(Lab.status == 1)
    if keywords:
        query = query.filter(
            (Lab.name.like(f"%{keywords}%")) | (Lab.location.like(f"%{keywords}%"))
        )

    labs = query.order_by(Lab.id.asc()).limit(limit).all()

    return [
        {
            "name": lab.name,
            "location": lab.location,
            "open_time": lab.open_time,
            "close_time": lab.close_time,
            "capacity": lab.capacity,
            "description": lab.description,
        }
        for lab in labs
    ]


def _list_lab_equipments(
    db: Session, lab_name: str, keywords: str | None = None
):
    lab = db.query(Lab).filter(Lab.name.like(f"%{lab_name}%")).first()
    if not lab:
        return {"error": f"没有找到名称包含“{lab_name}”的会议室"}

    query = db.query(Equipment).filter(Equipment.lab_id == lab.id)
    if keywords:
        query = query.filter(Equipment.name.like(f"%{keywords}%"))

    equipments = query.order_by(Equipment.id.asc()).all()

    return {
        "lab": lab.name,
        "total": len(equipments),
        "equipments": [
            {
                "name": item.name,
                "spec": item.spec,
                "quantity": item.quantity,
                "status": STATUS_TEXT.get(item.status, "未知"),
            }
            for item in equipments
        ],
    }


def run_tool(name: str, arguments: str | None, db: Session) -> str:
    """执行工具，统一返回 JSON 字符串（大模型只认字符串）"""
    try:
        args = json.loads(arguments) if arguments else {}
    except json.JSONDecodeError:
        return json.dumps({"error": "工具参数不是合法的 JSON"}, ensure_ascii=False)

    try:
        if name == "list_open_labs":
            result = _list_open_labs(
                db,
                keywords=args.get("keywords"),
                limit=args.get("limit", 10),
            )
        elif name == "list_lab_equipments":
            lab_name = args.get("lab_name") or ""
            if not lab_name:
                return json.dumps(
                    {"error": "缺少参数 lab_name"}, ensure_ascii=False
                )
            result = _list_lab_equipments(
                db, lab_name=lab_name, keywords=args.get("keywords")
            )
        else:
            return json.dumps(
                {"error": f"未知的工具：{name}"}, ensure_ascii=False
            )
    except Exception as exc:  # 工具内部出错不要拖垮整轮对话
        return json.dumps(
            {"error": f"工具执行失败：{exc}"}, ensure_ascii=False
        )

    return json.dumps(result, ensure_ascii=False)
