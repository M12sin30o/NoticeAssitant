#!/usr/bin/env python3
"""
BUPT 通知 AI 分析器 —— 从通知正文中提取待办事项和截止日期。

用法:
    python analyze_notices.py                # 分析 data/notices_full.json
    python analyze_notices.py -i 输入文件     # 指定输入文件

输出:
    data/todos.json  — 结构化待办卡片数据

依赖:
    pip install requests
"""

import argparse
import json
import os
import sys
from datetime import datetime

import requests

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(_SCRIPT_DIR, "data")

DEEPSEEK_API_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
DEEPSEEK_MODEL = "deepseek-v4-pro"

SYSTEM_PROMPT = """你是一个高校通知分析助手。用户会给你一条北京邮电大学校内通知的正文，请你提取关键信息并输出严格的 JSON 格式，不要输出其他任何内容。

分析要求：
1. 确定通知分类标签（category），必须从以下选一：
   - 教务：课程、考试、培养方案、学籍、教材
   - 讲座：学术报告、宣讲会、分享会、论坛
   - 生活：后勤、食堂、宿舍、体育场馆、交通、安全
   - 学工：学生工作、就业、实习、评优、资助、心理
   - 活动：文体活动、比赛、晚会、社团
   - 其他：无法归入以上的

2. 提取所有截止日期/时间节点（格式 YYYY-MM-DD 或 YYYY-MM-DD HH:MM），每个节点有 label 和 date

3. 提取需要执行的操作（如"提交材料""参会""报名""确认"等），每条一个短句

4. 判断紧急程度（urgency），只有两种：
   - 紧急：包含明确截止日期且距今很近，或需要立即行动
   - 一般：无明确截止日期或时间充裕

5. 生成一条 20 字以内的摘要（summary）

JSON 格式：
{
  "category": "教务",
  "deadlines": [{"label": "材料提交截止", "date": "2026-05-15 17:00"}],
  "actions": ["填写推荐表", "发送邮件至xxx@bupt.edu.cn"],
  "urgency": "紧急",
  "summary": "5月15日前提交邮政行业评优材料"
}

如果通知中没有明确的截止日期，deadlines 为空数组 []。如果不需要操作，actions 为空数组 []。"""


def load_env():
    """从 .env 文件加载环境变量。"""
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


def analyze_notice(api_key, title, content):
    """调用 DeepSeek API 分析单条通知。返回 dict 或 None。"""
    if not content or len(content) < 20:
        return None

    # 截断过长的正文（保留前 4000 字，足够提取关键信息）
    text = f"标题：{title}\n正文：{content[:4000]}"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": DEEPSEEK_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ],
        "temperature": 0.1,
        "max_tokens": 800,
    }

    try:
        resp = requests.post(DEEPSEEK_API_URL, headers=headers, json=payload, timeout=60)
        if resp.status_code != 200:
            print(f"    [!] HTTP {resp.status_code}: {resp.text[:300]}")
            return None
        data = resp.json()
        if "choices" not in data:
            print(f"    [!] 响应缺少 choices: {json.dumps(data, ensure_ascii=False)[:300]}")
            return None
        raw = data["choices"][0]["message"]["content"].strip()

        # 提取 JSON（处理模型可能包裹 ```json 的情况）
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1]
            if raw.endswith("```"):
                raw = raw[:-3]
        return json.loads(raw)
    except json.JSONDecodeError:
        print(f"    [!] JSON 解析失败，模型返回: {raw[:200]}")
        return None
    except requests.RequestException as e:
        print(f"    [!] API 请求失败: {e}")
        return None
    except (KeyError, IndexError) as e:
        print(f"    [!] 响应格式异常: {e}")
        return None


def main():
    parser = argparse.ArgumentParser(description="BUPT 通知 AI 分析器")
    parser.add_argument("-i", "--input", default=os.path.join(DATA_DIR, "notices_full.json"),
                        help="输入 JSON 文件路径")
    args = parser.parse_args()

    load_env()
    api_key = os.environ.get("DEEPSEEK_API_KEY")
    if not api_key:
        print("[!] 未找到 DEEPSEEK_API_KEY，请在 .env 中设置", file=sys.stderr)
        sys.exit(1)

    if not os.path.exists(args.input):
        print(f"[!] 输入文件不存在: {args.input}", file=sys.stderr)
        print("[!] 请先运行 crawl_notices.py --detail", file=sys.stderr)
        sys.exit(1)

    with open(args.input, "r", encoding="utf-8") as f:
        data = json.load(f)

    notices = data.get("notices", [])
    if not notices:
        print("[!] 没有通知数据")
        sys.exit(1)

    print(f"[*] 开始分析 {len(notices)} 条通知...")

    todos = []
    for i, notice in enumerate(notices, 1):
        title = notice["title"]
        content = notice.get("content", "")
        print(f"  [{i}/{len(notices)}] {title[:50]}...")

        analysis = analyze_notice(api_key, title, content)

        card = {
            "id": i,
            "title": title,
            "url": notice["url"],
            "date": notice.get("date"),
            "source": notice.get("source"),
            "analysis": analysis,
        }
        todos.append(card)

        if analysis:
            print(f"    -> 分类: {analysis.get('category')}, 紧急度: {analysis.get('urgency')}, 摘要: {analysis.get('summary')}")
        else:
            print(f"    -> 分析失败")

    # 按紧急度排序
    urgency_order = {"紧急": 0, "一般": 1}
    todos.sort(key=lambda x: urgency_order.get(
        (x.get("analysis") or {}).get("urgency", "一般"), 1
    ))

    # 输出
    os.makedirs(DATA_DIR, exist_ok=True)
    output_path = os.path.join(DATA_DIR, "todos.json")

    result = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total": len(todos),
        "urgent": sum(1 for t in todos if (t.get("analysis") or {}).get("urgency") == "紧急"),
        "normal": sum(1 for t in todos if (t.get("analysis") or {}).get("urgency") == "一般"),
        "cards": todos,
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"\n[+] 分析完成，结果已写入: {output_path}")
    print(f"[+] 共 {result['total']} 条，紧急 {result['urgent']} / 一般 {result['normal']}")


if __name__ == "__main__":
    main()
