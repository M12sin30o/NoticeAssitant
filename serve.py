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
from socketserver import ThreadingMixIn

import requests
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from cryptography.hazmat.backends import default_backend
from pywebpush import webpush, WebPushException

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(_SCRIPT_DIR, "data")
SUBSCRIPTIONS_FILE = os.path.join(DATA_DIR, "push_subscriptions.json")
TODOS_FILE = os.path.join(DATA_DIR, "todos.json")
COOKIES_FILE = os.path.join(DATA_DIR, "session_cookies.json")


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


class ThreadingHTTPServer(ThreadingMixIn, HTTPServer):
    """多线程 HTTP 服务器，支持并发请求。"""
    daemon_threads = True


_portal_session = None  # 缓存的已登录门户会话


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
        elif self.path == "/api/notices":
            self._serve_json_file(TODOS_FILE, "notices")
        elif self.path.startswith("/api/notice-detail"):
            self._serve_detail()
        elif self.path.startswith("/api/download"):
            self._serve_download()
        elif self.path.startswith("/api/proxy-image"):
            self._serve_image_proxy()
        elif self.path.startswith("/api/"):
            self._json({"error": "unknown endpoint"})
        elif self.path.startswith("/assets/") or self.path.startswith("/src/"):
            self._serve_static(self.path.lstrip("/"))
        elif self.path in ("/", "/index.html"):
            self._serve_frontend("index.html")
        elif self.path == "/manifest.json":
            self._json({
                "name": "北邮通知助手",
                "short_name": "BUPT通知",
                "start_url": "/",
                "display": "standalone",
                "background_color": "#FDF8ED",
                "theme_color": "#A3262A",
            })
        else:
            super().do_GET()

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

        elif self.path == "/api/sync":
            print("  [*] 触发同步...")
            self._run_sync()
            self._json({"ok": True, "message": "同步完成"})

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

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def _serve_detail(self):
        """根据 url 参数返回单条通知的详情内容。"""
        from urllib.parse import urlparse, parse_qs
        qs = parse_qs(urlparse(self.path).query)
        nurl = qs.get("url", [None])[0]
        full_path = os.path.join(DATA_DIR, "notices_full.json")
        if not os.path.exists(full_path):
            self._json({"error": "数据文件不存在"})
            return
        try:
            with open(full_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            notices = data.get("notices", data.get("cards", []))
            for n in notices:
                if n.get("url") == nurl:
                    self._json({
                        "title": n.get("title", ""),
                        "date": n.get("date", ""),
                        "source": n.get("source"),
                        "content": n.get("content", ""),
                        "content_html": n.get("content_html", ""),
                        "attachments": n.get("attachments", []),
                        "url": n.get("url", ""),
                    })
                    return
            self._json({"error": "未找到该通知"})
        except Exception as e:
            self._json({"error": str(e)})

    def _serve_json_file(self, path, key):
        """读取 JSON 文件并返回指定 key 的内容。"""
        if not os.path.exists(path):
            self._json({key: []})
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self._json({"notices": data.get("cards", data.get("notices", []))})
        except Exception as e:
            self._json({"error": str(e)})

    def _serve_static(self, rel_path):
        """从 frontend/dist 提供静态文件。"""
        dist = os.path.join(_SCRIPT_DIR, "frontend", "dist", rel_path)
        if not os.path.exists(dist):
            self.send_error(404)
            return
        ct = "text/javascript" if rel_path.endswith(".js") else \
             "text/css" if rel_path.endswith(".css") else \
             "image/svg+xml" if rel_path.endswith(".svg") else \
             "application/octet-stream"
        with open(dist, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", ct)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _serve_frontend(self, filename):
        """从 frontend/dist/ 提供 HTML 文件。"""
        dist = os.path.join(_SCRIPT_DIR, "frontend", "dist", filename)
        if os.path.exists(dist):
            with open(dist, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            self.send_response(302)
            self.send_header("Location", "/dashboard.html")
            self.end_headers()

    def _run_sync(self):
        """后台执行爬虫 + 分析管道。"""
        import subprocess
        python = sys.executable
        scripts = [
            os.path.join(_SCRIPT_DIR, "crawl_notices.py"),
            os.path.join(_SCRIPT_DIR, "analyze_notices.py"),
            os.path.join(_SCRIPT_DIR, "build_dashboard.py"),
        ]
        for script in scripts:
            try:
                subprocess.run([python, script, "--detail"] if "crawl" in script else [python, script],
                               cwd=_SCRIPT_DIR, timeout=120, capture_output=True)
            except Exception as e:
                print(f"    [!] {os.path.basename(script)} 失败: {e}")

    def _get_portal_session(self):
        """获取已登录的门户会话（缓存复用，避免每次下载都 CAS 登录）。"""
        global _portal_session
        import time as _time
        if _portal_session is not None:
            # 快速验证：检查缓存的 session 定时刷新
            elapsed = _time.time() - getattr(self, '_session_ts', 0)
            if elapsed < 1800:  # 30 分钟内复用
                return _portal_session
        sess = requests.Session()
        sess.proxies = {"http": None, "https": None}
        sess.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        })
        # 尝试加载缓存的 cookies
        if os.path.exists(COOKIES_FILE):
            try:
                with open(COOKIES_FILE, "r", encoding="utf-8") as f:
                    cookies = json.load(f)
                for name, value in cookies.items():
                    sess.cookies.set(name, value, domain="my.bupt.edu.cn")
                test = sess.get("http://my.bupt.edu.cn", timeout=10, allow_redirects=False)
                if test.status_code == 200 and "login" not in test.url.lower():
                    _portal_session = sess
                    self._session_ts = _time.time()
                    return sess
            except Exception:
                pass
        # Cookie 失效，重新登录
        from crawl_notices import cas_login
        username = os.environ.get("BUPT_USERNAME")
        password = os.environ.get("BUPT_PASSWORD")
        if not username or not password:
            return None
        ok, msg = cas_login(sess, username, password)
        if not ok:
            print(f"  [!] 下载代理登录失败: {msg}")
            return None
        # 保存 cookies
        cookie_dict = {}
        for c in sess.cookies:
            if "bupt" in (c.domain or ""):
                cookie_dict[c.name] = c.value
        with open(COOKIES_FILE, "w", encoding="utf-8") as f:
            json.dump(cookie_dict, f)
        _portal_session = sess
        self._session_ts = _time.time()
        return sess

    def _serve_image_proxy(self):
        """代理通知正文中的图片（携带登录态）。"""
        from urllib.parse import urlparse, parse_qs
        qs = parse_qs(urlparse(self.path).query)
        img_url = qs.get("url", [None])[0]
        if not img_url:
            self.send_error(400)
            return
        sess = self._get_portal_session()
        if not sess:
            self.send_error(500)
            return
        try:
            resp = sess.get(img_url, timeout=20)
            resp.raise_for_status()
            ct = resp.headers.get("Content-Type", "image/jpeg")
            body = resp.content
            self.send_response(200)
            self.send_header("Content-Type", ct)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "public, max-age=3600")
            self.end_headers()
            self.wfile.write(body)
        except Exception:
            self.send_error(502)

    def _serve_download(self):
        """代理下载附件（携带登录态 Cookie）。"""
        from urllib.parse import urlparse, parse_qs
        qs = parse_qs(urlparse(self.path).query)
        file_url = qs.get("url", [None])[0]
        if not file_url:
            self.send_error(400)
            return
        sess = self._get_portal_session()
        if not sess:
            self.send_error(500)
            return
        try:
            resp = sess.get(file_url, timeout=30, stream=True)
            resp.raise_for_status()
            filename = file_url.split("/")[-1] or "download"
            self.send_response(200)
            self.send_header("Content-Type", resp.headers.get("Content-Type", "application/octet-stream"))
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.send_header("Content-Length", str(resp.headers.get("Content-Length", 0)))
            self.end_headers()
            for chunk in resp.iter_content(chunk_size=8192):
                self.wfile.write(chunk)
        except Exception as e:
            self.send_error(502)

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

    server = ThreadingHTTPServer(("0.0.0.0", args.port), PushHandler)
    server.timeout = 0.5
    local_ip = _get_local_ip()
    print(f"\n  BUPT 通知推送服务器")
    print(f"  ──────────────────────")
    print(f"  电脑: http://localhost:{args.port}")
    print(f"  手机: http://{local_ip}:{args.port}")
    print(f"  ──────────────────────")
    print(f"  打开即看待办清单 · 允许通知可接收推送")
    print(f"  按 Ctrl+C 停止\n")

    running = True

    def shutdown(sig, frame):
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    while running:
        server.handle_request()

    server.server_close()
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
