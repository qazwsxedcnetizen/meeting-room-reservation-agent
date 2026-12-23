"""Check the local demo through Nginx. No reservation is confirmed."""
import argparse
import json
import urllib.request


def check(port):
    # Keep demo credentials on loopback. Do not follow cross-host redirects.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args):
            return None

    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    root = f"http://127.0.0.1:{port}"

    def post(path, payload, token=None):
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        req = urllib.request.Request(root + path, json.dumps(payload).encode(), headers)
        with opener.open(req, timeout=15) as resp:
            return json.load(resp)["data"]

    with opener.open(root + "/", timeout=10) as response:
        if "会议室预约系统" not in response.read().decode():
            raise RuntimeError("wrong page")
    token = post("/api/auth/login", {"username": "student", "password": "123456"})["token"]
    if not token:
        raise RuntimeError("no token")
    answer = post("/api/ai/chat", {"messages": [
        {"role": "user", "content": "明天下午三点，4个人开会，开一小时"}
    ]}, token)["content"]
    if "方案号：" not in answer or "15:00" not in answer:
        raise RuntimeError("expected an available demo room in a clean database")
    print("PASS: home, login, proxy, booking preview; no confirmation sent")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--port", type=int, default=8080)
    check(cli.parse_args().port)
