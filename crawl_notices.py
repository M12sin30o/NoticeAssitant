#!/usr/bin/env python3
"""
BUPT 信息门户通知爬虫

用法:
    python crawl_notices.py                  # 抓取通知列表（终端输出 JSON）
    python crawl_notices.py --detail          # 抓取列表 + 详情页正文，存入 data/
    python crawl_notices.py -u 学号 -p 密码   # 命令行传参

依赖:
    pip install requests beautifulsoup4
"""

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup


def load_env():
    """从脚本同目录的 .env 文件加载环境变量（仅设置尚未存在的键）。"""
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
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
            # 去除首尾引号（支持单引号和双引号）
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
                value = value[1:-1]
            if key and key not in os.environ:
                os.environ[key] = value


# ── CAS 认证相关常量 ──────────────────────────────────────────────
CAS_HOST = "auth.bupt.edu.cn"
CAS_LOGIN_URL = f"https://{CAS_HOST}/authserver/login"
PORTAL_HOST = "my.bupt.edu.cn"
PORTAL_URL = f"http://{PORTAL_HOST}"
# service 参数告诉 CAS 登录成功后跳转回哪里
SERVICE_URL = (
    f"http://{PORTAL_HOST}:80/system/resource/code/auth/clogin.jsp"
    f"?owner=1664271694"
)

# 通知列表页面 URL（博达高校网站群管理系统）
NOTICE_URL = "/list.jsp?urltype=tree.TreeTempUrl&wbtreeid=1154"

# 数据输出目录
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(_SCRIPT_DIR, "data")


def create_session():
    """
    创建 requests.Session，配置直连（绕过代理）和必要的请求头。
    """
    session = requests.Session()
    # 直连校园网，不走代理
    session.proxies = {"http": None, "https": None}
    session.headers.update({
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/125.0.0.0 Safari/537.36"
        ),
        "Accept": (
            "text/html,application/xhtml+xml,application/xml;"
            "q=0.9,image/webp,*/*;q=0.8"
        ),
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    })
    return session


def extract_execution(html):
    """
    从 CAS 登录页面 HTML 中提取 execution 令牌。
    如果找不到，抛出 ValueError。
    """
    soup = BeautifulSoup(html, "html.parser")
    execution_input = soup.find("input", {"name": "execution"})
    if execution_input and execution_input.get("value"):
        return execution_input["value"]

    # 备选：用正则从整个 HTML 抓取
    match = re.search(
        r'name="execution"\s+value="([^"]+)"', html
    )
    if match:
        return match.group(1)

    raise ValueError("无法从登录页面提取 execution 令牌，页面结构可能已变更")


def extract_error(html):
    """提取 CAS 登录页面的错误信息（如有）。"""
    soup = BeautifulSoup(html, "html.parser")
    error_div = soup.find("div", {"id": "errorDiv"})
    if error_div:
        error_p = error_div.find("p")
        if error_p:
            return error_p.text.strip()

    # 备选：从 iframe 内的 errorMessage 提取
    match = re.search(r'id="errorMessage"[^>]*>([^<]+)<', html)
    if match:
        return match.group(1).strip()
    return None


def cas_login(session, username, password):
    """
    执行 CAS 登录流程。

    返回:
        (success: bool, message: str)
    """
    # Step 1: 访问 CAS 登录页，获取 execution 令牌
    params = {"service": SERVICE_URL}
    print(f"[*] 正在访问登录页: {CAS_LOGIN_URL}")
    resp = session.get(CAS_LOGIN_URL, params=params, timeout=15)
    resp.raise_for_status()

    try:
        execution = extract_execution(resp.text)
    except ValueError as e:
        # 保存登录页 HTML 用于排查
        _dump_debug("login_page.html", resp.text)
        return False, str(e)

    print(f"[*] 获取到 execution 令牌: {execution[:40]}...")

    # Step 2: 构造并提交登录表单
    login_data = {
        "username": username,
        "password": password,
        "type": "username_password",
        "execution": execution,
        "_eventId": "submit",
    }

    print(f"[*] 正在登录 (用户名: {username}, 密码: {password[0]}***{password[-1] if len(password) > 1 else ''})")

    resp = session.post(
        CAS_LOGIN_URL,
        params=params,
        data=login_data,
        timeout=15,
        allow_redirects=True,
    )

    print(f"[*] 登录后最终 URL: {resp.url}")

    # Step 3: 判断登录结果
    error = extract_error(resp.text)
    if error:
        _dump_debug("login_error.html", resp.text)
        return False, f"登录失败: {error}"

    # CAS 成功后会重定向到 my.bupt.edu.cn
    redirected_to_portal = PORTAL_HOST in resp.url or any(
        PORTAL_HOST in r.url for r in resp.history
    )
    if redirected_to_portal:
        return True, "登录成功"

    # 检查是否还在 CAS 页面（可能需要验证码）
    if CAS_HOST in urlparse(resp.url).netloc:
        _dump_debug("login_stuck.html", resp.text)
        if "captcha" in resp.text.lower():
            return False, "需要验证码，请稍后再试或手动处理验证码"
        return False, "登录后仍在 CAS 页面，可能需要验证码或其他验证"

    return True, "登录完成"


def _dump_debug(filename, content):
    """保存调试用 HTML 文件。"""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"[!] 调试信息已保存到 {filename}")


def fetch_page(session, url, timeout=15):
    """抓取页面，返回 BeautifulSoup 对象。"""
    resp = session.get(url, timeout=timeout)
    resp.raise_for_status()
    # 处理编码：优先从 HTML meta 标签提取，否则用 chardet 推测
    meta_match = re.search(
        rb'<meta[^>]+charset=["\']?([a-zA-Z0-9_-]+)', resp.content
    )
    if meta_match:
        resp.encoding = meta_match.group(1).decode("ascii")
    else:
        resp.encoding = resp.apparent_encoding
    return BeautifulSoup(resp.text, "html.parser")


def extract_notices_from_html(soup, base_url):
    """
    从页面 HTML 中提取通知列表。

    尝试多种常见的通知列表结构：
      1. <ul>/<ol> 中包含 <a> 且有标题文本
      2. 带有 notice/news/info 等 class 的容器
      3. 表格形式的通知列表

    返回 list[dict]。
    """
    notices = []
    seen_urls = set()

    # ── 策略 1: 查找带有语义化 class/id 的容器 ──
    for selector in [
        "[class*=notice]",
        "[class*=news]",
        "[class*=info-list]",
        "[class*=announce]",
        "[id*=notice]",
        "[id*=news]",
        "[id*=announce]",
    ]:
        for container in soup.select(selector):
            for a_tag in container.find_all("a", href=True):
                url = urljoin(base_url, a_tag["href"])
                title = a_tag.get_text(strip=True)
                if title and len(title) >= 4 and url not in seen_urls:
                    seen_urls.add(url)
                    notices.append(_build_notice_item(a_tag, title, url))

    if notices:
        return _deduplicate(notices)

    # ── 策略 2: 遍历所有列表中的链接 ──
    for list_tag in soup.find_all(["ul", "ol"]):
        for li in list_tag.find_all("li"):
            a_tag = li.find("a", href=True)
            if not a_tag:
                continue
            url = urljoin(base_url, a_tag["href"])
            title = a_tag.get_text(strip=True)
            if title and len(title) >= 4 and url not in seen_urls:
                seen_urls.add(url)
                # 尝试从 <li> 中提取日期
                date_text = None
                date_span = li.find("span", class_=re.compile(r"date|time"))
                if date_span:
                    date_text = date_span.get_text(strip=True)
                notices.append(
                    _build_notice_item(a_tag, title, url, date_text)
                )

    if notices:
        return _deduplicate(notices)

    # ── 策略 3: 表格形式 ──
    for table in soup.find_all("table"):
        for row in table.find_all("tr")[1:]:  # 跳过表头
            cells = row.find_all("td")
            if not cells:
                continue
            a_tag = cells[0].find("a", href=True) if cells else None
            if a_tag:
                url = urljoin(base_url, a_tag["href"])
                title = a_tag.get_text(strip=True)
                if title and len(title) >= 4 and url not in seen_urls:
                    seen_urls.add(url)
                    date_text = cells[-1].get_text(strip=True) if len(cells) > 1 else None
                    notices.append(
                        _build_notice_item(a_tag, title, url, date_text)
                    )

    return _deduplicate(notices)


def _build_notice_item(a_tag, title, url, date_text=None):
    """从 <a> 标签构建一条通知记录。"""
    item = {
        "title": title,
        "url": url,
        "source": None,
        "date": None,
    }

    # 尝试提取日期
    if not date_text:
        parent_text = a_tag.parent.get_text(strip=True) if a_tag.parent else ""
        # 优先匹配完整日期 YYYY-MM-DD 或 YYYY/MM/DD
        date_match = re.search(
            r"(\d{4}[-/]\d{1,2}[-/]\d{1,2})",
            parent_text,
        )
        # 排除误匹配：如果匹配结果前面紧挨着数字，跳过（如 2025-2026 中的 25-20）
        if date_match:
            start = date_match.start(1)
            if start > 0 and parent_text[start - 1].isdigit():
                date_match = None
        if not date_match:
            # 回退：独立的 MM-DD（前后不能是数字）
            date_match = re.search(
                r"(?<!\d)(\d{1,2}[-/]\d{1,2})(?!\d)",
                parent_text,
            )
        if date_match:
            date_text = date_match.group(1)

    if date_text:
        item["date"] = date_text

    # 尝试提取来源/发布部门
    parent = a_tag.parent
    if parent:
        source_match = re.search(r"(\[[^\]]+\])", parent.get_text(strip=True))
        if source_match:
            item["source"] = source_match.group(1).strip("[]")

    return item


def _deduplicate(notices):
    """按 URL 去重，保持顺序。"""
    seen = set()
    result = []
    for n in notices:
        if n["url"] not in seen:
            seen.add(n["url"])
            result.append(n)
    return result


def _merge_notices(existing, new_items):
    """将新通知合并到已有列表，按 URL 去重（修改 existing 原地）。"""
    seen = {n["url"] for n in existing}
    for n in new_items:
        if n["url"] not in seen:
            seen.add(n["url"])
            existing.append(n)


def fetch_notice_detail(session, url, timeout=15):
    """
    抓取单条通知的详情页，提取正文文本。

    返回 dict: {content, pub_date, source, attachments} 或 None。
    """
    try:
        soup = fetch_page(session, url, timeout=timeout)
    except requests.RequestException:
        return None

    # ── 提取正文 ──
    content_el = None
    for selector in [
        "#article_content",
        ".article_content",
        "[class*=article-con]",
        "[class*=news-con]",
        "[class*=news_text]",
        "[class*=art_content]",
        ".v_news_content",
        ".newscontent",
        "[id*=Article]",
        "[class*=Article]",
        "#zoom",
        ".TRS_Editor",
        ".Custom_UnionStyle",
    ]:
        el = soup.select_one(selector)
        if el:
            text = el.get_text(separator="\n", strip=True)
            if len(text) > 100:
                content_el = el
                break

    if not content_el:
        # 回退：从 body 中尝试切掉导航和页脚
        body = soup.find("body")
        if body:
            # 移除明显的导航/页脚元素
            for noise in body.select(
                "script,style,nav,footer,.footer,.nav,.navbar,.header,.top,"
                + ".sidebar,.side,.menu,.breadcrumb,.copyright,.banquan,"
                + "[class*=nav],[class*=menu],[class*=header],[class*=footer],"
                + "[class*=sidebar],[class*=copyright]"
            ):
                noise.decompose()
            # 找最长的文本块
            best, best_len = None, 0
            for el in body.select("div,td,table,section"):
                t = el.get_text(separator="\n", strip=True)
                if len(t) > best_len:
                    best, best_len = el, len(t)
            if best and best_len > 200:
                content_el = best
            else:
                content_el = body

    if not content_el:
        return None

    # 纯文本版（给 AI 分析用）
    content_text = content_el.get_text(separator="\n", strip=True)

    # HTML 版（给前端展示用）
    # 移除无意义的标签但保留结构化标签和文本
    from bs4 import NavigableString, Tag

    def clean_html(el):
        """递归清理 HTML：移除 style/script，精简属性，保留结构。"""
        if isinstance(el, NavigableString):
            return
        # 移除无用标签
        if el.name in {"style", "script", "noscript", "iframe", "object", "embed"}:
            el.decompose()
            return
        # 清理属性 + 转换图片/链接 URL 为代理地址
        if el.name == "a" and el.get("href"):
            href = el["href"]
            abs_href = urljoin(url, href)
            # 附件链接走下载代理
            if any(abs_href.lower().endswith(ext) for ext in
                   ('.pdf', '.doc', '.docx', '.xls', '.xlsx', '.zip', '.rar', '.ppt', '.pptx')):
                el["href"] = f"/api/download?url={abs_href}"
            else:
                el["href"] = abs_href
            el.attrs = {"href": el["href"]}
        elif el.name == "img":
            src = el.get("src", "")
            if src and not src.startswith("data:"):
                abs_src = urljoin(url, src)
                if "my.bupt.edu.cn" in abs_src:
                    el["src"] = f"/api/proxy-image?url={abs_src}"
                else:
                    el["src"] = abs_src
            el.attrs = {k: v for k, v in el.attrs.items() if k in ("src", "alt")}
        elif el.name == "table":
            el.attrs = {}
        else:
            el.attrs = {}
        # 递归处理子元素
        for child in list(el.children):
            if isinstance(child, Tag):
                clean_html(child)

    clean_html(content_el)
    # 只取 body 内的内容（如果有 body），否则直接用 content_el
    inner = content_el.find("body") or content_el
    # decode_contents() 输出内部 HTML，不包含最外层标签本身
    content_html = inner.decode_contents()

    # ── 提取详情页上的发布日期 ──
    pub_date = None
    for el in soup.select("[class*=date], [class*=time], [class*=info], .article-info"):
        text = el.get_text(strip=True)
        m = re.search(r"(\d{4}[-/]\d{1,2}[-/]\d{1,2})", text)
        if m:
            start = m.start(1)
            if start == 0 or not text[start - 1].isdigit():
                pub_date = m.group(1)
                break

    # ── 提取来源部门 ──
    source = None
    for el in soup.select("[class*=source], [class*=from], [class*=department]"):
        text = el.get_text(strip=True)
        text = re.sub(r"^(来源|发布|部门)[：:]\s*", "", text)
        if text and len(text) < 50:
            source = text
            break

    # ── 提取附件链接 ──
    attachments = []
    for a in soup.select("a[href$='.pdf'], a[href$='.doc'], a[href$='.docx'], a[href$='.xls'], a[href$='.xlsx'], a[href$='.zip'], a[href$='.rar']"):
        att_url = urljoin(url, a.get("href", ""))
        att_name = a.get_text(strip=True) or att_url.split("/")[-1]
        attachments.append({"name": att_name, "url": att_url})

    return {
        "content": content_text,        # 纯文本，给 AI 分析
        "content_html": content_html,   # 保留格式的 HTML，给前端展示
        "pub_date": pub_date,
        "source": source,
        "attachments": attachments,
    }


def crawl_notices(username, password, fetch_details=False):
    """
    主流程：登录 -> 抓取通知 -> 返回 JSON 结构。
    """
    session = create_session()

    # ── 登录 ──
    print(f"[*] 正在登录 {PORTAL_HOST} ...")
    success, message = cas_login(session, username, password)
    if not success:
        print(f"[!] {message}", file=sys.stderr)
        return {
            "status": "error",
            "message": message,
            "notices": [],
        }

    print(f"[+] {message}")

    # 保存会话 Cookie 供 serve.py 的下载代理使用
    cookie_dict = {}
    for c in session.cookies:
        if "bupt" in (c.domain or ""):
            cookie_dict[c.name] = c.value
    if cookie_dict:
        os.makedirs(DATA_DIR, exist_ok=True)
        cookies_path = os.path.join(DATA_DIR, "session_cookies.json")
        with open(cookies_path, "w", encoding="utf-8") as f:
            json.dump(cookie_dict, f)

    # ── 抓取通知 ──
    all_notices = []
    notice_url = urljoin(PORTAL_URL, NOTICE_URL)

    for page in range(1, 6):  # 最多抓 5 页
        page_url = f"{notice_url}&page={page}" if page > 1 else notice_url
        try:
            print(f"[*] 抓取第 {page} 页: {page_url}")
            soup = fetch_page(session, page_url)
            notices = extract_notices_from_html(soup, page_url)
            if notices:
                before = len(all_notices)
                _merge_notices(all_notices, notices)
                new_count = len(all_notices) - before
                print(f"[+] 提取到 {len(notices)} 条，新增 {new_count} 条（去重后）")
                if new_count == 0:
                    print("[-] 无新通知，停止翻页")
                    break
            else:
                print(f"[-] 第 {page} 页未找到通知列表，停止翻页")
                if page == 1:
                    _dump_debug("notice_list.html", str(soup))
                break
        except requests.RequestException as e:
            print(f"[-] 访问失败: {e}")
            if page == 1:
                print("[!] 首页抓取失败，可能是会话过期")
            break

    print(f"\n[*] 共获取 {len(all_notices)} 条唯一通知")

    # ── 抓取详情页（可选）──
    if fetch_details and all_notices:
        print(f"\n[*] 开始抓取详情页正文...")
        for i, notice in enumerate(all_notices, 1):
            url = notice["url"]
            print(f"  [{i}/{len(all_notices)}] {notice['title'][:40]}...")
            detail = fetch_notice_detail(session, url)
            if detail:
                notice["content"] = detail["content"]
                notice["content_html"] = detail["content_html"]
                if detail["pub_date"] and not notice["date"]:
                    notice["date"] = detail["pub_date"]
                if detail["source"]:
                    notice["source"] = detail["source"]
                notice["attachments"] = detail.get("attachments", [])
            else:
                notice["content"] = None
                print(f"    [!] 未能提取正文")
            time.sleep(0.5)  # 请求间隔，避免给服务器造成压力

    # ── 组装结果 ──
    result = {
        "status": "ok",
        "message": message,
        "total": len(all_notices),
        "crawled_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "notices": all_notices,
    }

    return result


def main():
    load_env()

    parser = argparse.ArgumentParser(
        description="BUPT 信息门户通知爬虫 - CAS 认证 + 通知抓取"
    )
    parser.add_argument(
        "-u", "--username",
        default=os.environ.get("BUPT_USERNAME"),
        help="学工号（可从 .env 文件读取）"
    )
    parser.add_argument(
        "-p", "--password",
        default=os.environ.get("BUPT_PASSWORD"),
        help="统一身份认证密码（可从 .env 文件读取）"
    )
    parser.add_argument(
        "-o", "--output",
        help="输出 JSON 文件路径"
    )
    parser.add_argument(
        "--detail", action="store_true",
        help="同时抓取每条通知的详情页正文，结果存入 data/ 目录"
    )
    args = parser.parse_args()

    if not args.username or not args.password:
        parser.error(
            "缺少学号或密码。请在 .env 文件中设置 BUPT_USERNAME 和 BUPT_PASSWORD，"
            "或通过 -u/-p 参数传入。"
        )

    result = crawl_notices(args.username, args.password, fetch_details=args.detail)

    # 如果登录失败，以非零退出码退出
    if result["status"] != "ok":
        print(f"\n[!] {result['message']}", file=sys.stderr)
        sys.exit(1)

    json_str = json.dumps(result, ensure_ascii=False, indent=2)

    if args.detail:
        # 详情模式：完整数据写文件，终端只打摘要
        os.makedirs(DATA_DIR, exist_ok=True)
        list_path = os.path.join(DATA_DIR, "notices_list.json")
        full_path = os.path.join(DATA_DIR, "notices_full.json")
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(json_str)

        # 写一份不含正文的轻量列表
        light = {k: v for k, v in result.items() if k != "notices"}
        light["notices"] = [
            {k: v for k, v in n.items() if k != "content"}
            for n in result["notices"]
        ]
        with open(list_path, "w", encoding="utf-8") as f:
            json.dump(light, f, ensure_ascii=False, indent=2)

        has_content = sum(1 for n in result["notices"] if n.get("content"))
        print(f"\n[+] 列表已写入: {list_path}")
        print(f"[+] 完整数据已写入: {full_path}")
        print(f"[+] 共 {result['total']} 条通知，{has_content} 条已提取正文")
    elif args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(json_str)
        print(f"\n[+] 结果已写入 {args.output}")
        print(f"[+] 共 {result['total']} 条通知")
    else:
        # 终端模式：不输出正文，避免刷屏
        light = {k: v for k, v in result.items() if k != "notices"}
        light["notices"] = [
            {k: v for k, v in n.items() if k != "content"}
            for n in result["notices"]
        ]
        print("\n" + json.dumps(light, ensure_ascii=False, indent=2))
        print(f"\n[+] 共 {result['total']} 条通知（不含正文）")
        print("[!] 使用 --detail 抓取正文，或 -o 输出到文件")


if __name__ == "__main__":
    main()
