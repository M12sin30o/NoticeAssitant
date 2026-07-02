#!/usr/bin/env python3
"""
BUPT 通知推送服务器

用法:
    python serve.py                  # 启动服务器 (默认端口 8899)
    python serve.py --push           # 启动时立即推送一次
    python serve.py --push-only      # 仅推送一次后退出

依赖:
    pip install requests pywebpush cryptography
"""

import argparse
import json
import os
import signal
import sys
import time
from base64 import urlsafe_b64decode, urlsafe_b64encode
from datetime import datetime
from http.server import HTTPServer, SimpleHTTPRequestHandler

import requests
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from cryptography.hazmat.backends import default_backend
from pywebpush import webpush, WebPushException

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(_SCRIPT_DIR, "data")
SUBSCRIPTIONS_FILE = os.path.join(DATA_DIR, "push_subscriptions.json")
TODOS_FILE = os.path.join(DATA_DIR, "todos.json")


def load_env():
    env_path = os.path.join(_SCRIPT_DIR, ".env")
    if not os.path.exists(env_path):
        return
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
                value = value[1:-1]
            if key and key not in os.environ:
                os.environ[key] = value


def get_vapid_keys():
    """获取或生成 VAPID 密钥对。返回 (private_key_b64, public_key_b64)。"""
    private_key = os.environ.get("VAPID_PRIVATE_KEY")
    public_key = os.environ.get("VAPID_PUBLIC_KEY")

    if private_key and public_key:
        return private_key, public_key

    # 生成 ECDSA P-256 密钥对
    priv = ec.generate_private_key(ec.SECP256R1(), default_backend())
    pub = priv.public_key()

    # 私钥: raw 32 bytes → url-safe base64
    priv_raw = priv.private_numbers().private_value.to_bytes(32, 'big')
    priv_b64 = urlsafe_b64encode(priv_raw).rstrip(b'=').decode()

    # 公钥: uncompressed point (65 bytes: 04 + x + y) → url-safe base64
    pub_bytes = pub.public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
    pub_b64 = urlsafe_b64encode(pub_bytes).rstrip(b'=').decode()

    # 保存到 .env
    env_path = os.path.join(_SCRIPT_DIR, ".env")
    with open(env_path, "a", encoding="utf-8") as f:
        f.write(f"\nVAPID_PRIVATE_KEY={priv_b64}\n")
        f.write(f"VAPID_PUBLIC_KEY={pub_b64}\n")
    os.environ["VAPID_PRIVATE_KEY"] = priv_b64
    os.environ["VAPID_PUBLIC_KEY"] = pub_b64

    print(f"[+] 已生成 VAPID 密钥对")
    return priv_b64, pub_b64


def load_subscriptions():
    if os.path.exists(SUBSCRIPTIONS_FILE):
        with open(SUBSCRIPTIONS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_subscriptions(subs):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(SUBSCRIPTIONS_FILE, "w", encoding="utf-8") as f:
        json.dump(subs, f, ensure_ascii=False, indent=2)


def send_push_notifications():
    """读取待办数据，向所有订阅推送紧急通知。"""
    subs = load_subscriptions()
    if not subs:
        print("[-] 没有推送订阅（需先在手机上打开页面并允许通知）")
        return

    urgent_items = []
    if os.path.exists(TODOS_FILE):
        with open(TODOS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        for card in data.get("cards", []):
            a = card.get("analysis") or {}
            if a.get("urgency") in ("紧急",):
                dls = a.get("deadlines", [])
                dl_text = " / ".join(
                    f"{d['label']}: {d['date']}" for d in dls
                ) if dls else ""
                urgent_items.append({
                    "title": a.get("summary", card["title"])[:80],
                    "deadline": dl_text,
                    "url": card.get("url", ""),
                })

    if not urgent_items:
        print("[-] 没有紧急待办")
        return

    priv_key, pub_key = get_vapid_keys()

    title = f"BUPT · {len(urgent_items)} 条紧急待办"
    body_parts = [f"• {it['title'][:50]}" for it in urgent_items[:3]]
    body = "\n".join(body_parts)
    if len(urgent_items) > 3:
        body += f"\n... 等{len(urgent_items)}条"

    payload = json.dumps({
        "title": title,
        "body": body,
    })

    claims = {"sub": "mailto:bupt@example.com"}
    success, failed = 0, 0
    for sub in subs:
        try:
            webpush(
                subscription_info=sub,
                data=payload,
                vapid_private_key=priv_key,
                vapid_claims=claims,
            )
            success += 1
        except WebPushException as e:
            print(f"  [!] 推送失败: {e}")
            failed += 1

    print(f"\n[+] 推送完成: {success} 成功 / {failed} 失败")
    print(f"    标题: {title}")


class PushHandler(SimpleHTTPRequestHandler):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DATA_DIR, **kwargs)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length) if length > 0 else b"{}"

        if self.path == "/subscribe":
            sub = json.loads(body)
            subs = load_subscriptions()
            if sub not in subs:
                subs.append(sub)
                save_subscriptions(subs)
                print(f"  [+] 新设备订阅 (共 {len(subs)} 个)")
            self._json({"ok": True, "count": len(subs)})

        elif self.path == "/push":
            send_push_notifications()
            self._json({"ok": True})

        elif self.path == "/unsubscribe":
            sub = json.loads(body)
            subs = load_subscriptions()
            subs = [s for s in subs if s.get("endpoint") != sub.get("endpoint")]
            save_subscriptions(subs)
            print(f"  [-] 取消订阅 (剩余 {len(subs)} 个)")
            self._json({"ok": True})

        else:
            self.send_error(404)

    def do_GET(self):
        if self.path == "/vapid-public-key":
            _, pub_key = get_vapid_keys()
            self._json({"publicKey": pub_key})
        else:
            super().do_GET()

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def _json(self, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        if any(k in str(args) for k in ("subscribe", "push", "vapid")):
            print(f"  [{datetime.now().strftime('%H:%M:%S')}] {args[0]}")


def main():
    load_env()

    parser = argparse.ArgumentParser(description="BUPT 通知推送服务器")
    parser.add_argument("--port", type=int, default=8899, help="服务器端口")
    parser.add_argument("--push", action="store_true", help="启动时推送一次")
    parser.add_argument("--push-only", action="store_true", help="仅推送一次")
    args = parser.parse_args()

    # 确保 VAPID 密钥已就绪
    pk, _ = get_vapid_keys()
    print(f"[*] VAPID 公钥: {pk[:16]}...")

    if args.push_only:
        send_push_notifications()
        return

    if args.push:
        send_push_notifications()

    server = HTTPServer(("0.0.0.0", args.port), PushHandler)
    local_ip = _get_local_ip()
    print(f"\n  BUPT 通知推送服务器")
    print(f"  ──────────────────────")
    print(f"  电脑: http://localhost:{args.port}")
    print(f"  手机: http://{local_ip}:{args.port}")
    print(f"  ──────────────────────")
    print(f"  手机打开 → 允许通知 → 收到推送")
    print(f"  按 Ctrl+C 停止\n")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[+] 已停止")


def _get_local_ip():
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


if __name__ == "__main__":
    main()
