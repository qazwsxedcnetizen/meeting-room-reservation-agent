"""Compare slot extraction only, never submit a booking or contact a paid endpoint."""
import argparse
import json
import os
import time
import urllib.request
from datetime import datetime
from statistics import mean

os.environ.update(DATABASE_URL="sqlite://", JWT_SECRET_KEY="local-benchmark-" * 3, LLM_API_KEY="")
from app.services.booking_chat import parse_request

NOW = datetime(2026, 6, 1, 8)
CASES = [
    ("明天下午三点，4个人开会，开一小时", [4, "2026-06-02", "15:00", "16:00"]),
    ("后天上午九点半，6人开会，半小时", [6, "2026-06-03", "09:30", "10:00"]),
    ("今天14:20，10人预约45分钟", [10, "2026-06-01", "14:20", "15:05"]),
    ("2026-06-05 10:00，3个人开会，开两小时", [3, "2026-06-05", "10:00", "12:00"]),
    ("明天上午十点，八个人开会，开一小时", [8, "2026-06-02", "10:00", "11:00"]),
    ("后天15:15预约会议室，12人，30分钟", [12, "2026-06-03", "15:15", "15:45"]),
]


def extract(question, args):
    prompt = ("现在是2026-06-01 08:00。提取预约参数，只输出 JSON 数组，格式为"
              '[人数,"YYYY-MM-DD","HH:MM","HH:MM"]，最后两项为开始和结束时间。')
    body = {"model": args.model, "temperature": 0, "max_tokens": 72,
            "messages": [{"role": "system", "content": prompt}, {"role": "user", "content": question}]}
    req = urllib.request.Request(f"http://127.0.0.1:{args.port}/v1/chat/completions",
                                 data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as response:
        result = json.load(response)
    try:
        fields = json.loads(result["choices"][0]["message"]["content"])
    except json.JSONDecodeError:
        fields = None
    return fields, result["usage"]["total_tokens"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="qwen-lab")
    parser.add_argument("--port", type=int, default=11434)
    args = parser.parse_args()
    for name, function in [("rule", lambda q: (list(parse_request(q, NOW)), 0)),
                           ("llm", lambda q: extract(q, args))]:
        function("今天下午一点，五个人开会，开半小时")
        times, tokens, correct = [], 0, 0
        for question, expected in CASES:
            start = time.perf_counter()
            fields, usage = function(question)
            times.append(1000 * (time.perf_counter() - start))
            tokens += usage
            correct += fields == expected
            print(name, question, fields, usage)
        print(f"{name}: exact={correct}/{len(CASES)} mean={mean(times):.4f}ms tokens={tokens}")
