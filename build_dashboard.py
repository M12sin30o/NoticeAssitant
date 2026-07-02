#!/usr/bin/env python3
"""
将 todos.json 渲染为移动端 PWA 卡片页面（可安装到手机桌面）。

用法:
    python build_dashboard.py
"""

import argparse
import json
import os
import sys

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(_SCRIPT_DIR, "data")

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="BUPT通知">
<meta name="theme-color" content="#1a237e">
<link rel="manifest" href="data:application/json,__MANIFEST__">
<title>BUPT 通知助手</title>
<style>
* { margin:0; padding:0; box-sizing:border-box; }
body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif; background: #f0f2f5; color: #333; -webkit-tap-highlight-color: transparent; user-select: none; }

/* ── 顶部导航 ── */
.nav { background: linear-gradient(135deg, #1a237e 0%, #283593 100%); color: #fff; position: sticky; top: 0; z-index: 100; }
.nav-top { padding: 12px 16px 0; display: flex; justify-content: space-between; align-items: center; }
.nav-top h1 { font-size: 20px; font-weight: 700; }
.nav-top .time { font-size: 11px; opacity: .7; }
.nav-tabs { display: flex; gap: 0; margin-top: 12px; padding: 0 16px; }
.nav-tab { flex: 1; text-align: center; padding: 10px 0; font-size: 14px; font-weight: 500; opacity: .6; border-bottom: 3px solid transparent; cursor: pointer; transition: all .2s; }
.nav-tab.active { opacity: 1; border-bottom-color: #fff; }

/* ── 统计栏 ── */
.stats-row { display: flex; gap: 10px; padding: 14px 16px; overflow-x: auto; -webkit-overflow-scrolling: touch; }
.stats-row::-webkit-scrollbar { display: none; }
.stat-chip { flex: 0 0 auto; min-width: 66px; background: #fff; border-radius: 12px; padding: 12px 16px; text-align: center; box-shadow: 0 1px 4px rgba(0,0,0,.04); }
.stat-chip .n { font-size: 26px; font-weight: 700; line-height: 1; }
.stat-chip .l { font-size: 11px; color: #999; margin-top: 4px; }
.stat-chip.urg .n { color: #e53935; }
.stat-chip.att .n { color: #ff9800; }
.stat-chip.nor .n { color: #4caf50; }

/* ── 筛选 ── */
.filter-row { display: flex; gap: 8px; padding: 0 16px 12px; flex-wrap: wrap; }
.filter-chip { padding: 6px 14px; border-radius: 16px; border: 1.5px solid #ddd; background: #fff; font-size: 13px; cursor: pointer; transition: all .2s; white-space: nowrap; }
.filter-chip.on { background: #1a237e; color: #fff; border-color: #1a237e; }

/* ── 容器 ── */
.main { max-width: 680px; margin: 0 auto; padding: 0 12px 100px; }
.view { display: none; }
.view.show { display: block; }

/* ── 卡片 ── */
.card { background: #fff; border-radius: 14px; padding: 16px; margin-bottom: 10px; box-shadow: 0 1px 6px rgba(0,0,0,.04); border-left: 4px solid #e0e0e0; cursor: pointer; transition: transform .12s, box-shadow .12s; }
.card:active { transform: scale(.98); }
.card.urgent { border-left-color: #e53935; }
.card.attention { border-left-color: #ff9800; }
.card.normal { border-left-color: #4caf50; }
.card .row1 { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; margin-bottom: 6px; }
.badge { font-size: 11px; padding: 2px 8px; border-radius: 8px; font-weight: 600; }
.bg-urgent { background: #ffebee; color: #c62828; }
.bg-attention { background: #fff3e0; color: #e65100; }
.bg-normal { background: #e8f5e9; color: #2e7d32; }
.bg-type { background: #e3f2fd; color: #1565c0; }
.bg-student { background: #f3e5f5; color: #7b1fa2; }
.card .title { font-size: 15px; font-weight: 600; line-height: 1.4; color: #222; margin-bottom: 4px; }
.card .dl { font-size: 13px; color: #e53935; font-weight: 500; margin: 4px 0; }
.card .dl i { background: #ffebee; padding: 2px 6px; border-radius: 4px; font-style: normal; }
.card .act { font-size: 12px; color: #666; margin-top: 6px; line-height: 1.5; }
.card .sum { font-size: 12px; color: #999; margin-top: 6px; }
.card .date { font-size: 11px; color: #bbb; }
.card-detail { display: none; margin-top: 10px; padding-top: 10px; border-top: 1px solid #eee; font-size: 13px; color: #555; line-height: 1.7; max-height: 180px; overflow-y: auto; white-space: pre-wrap; }
.card.open .card-detail { display: block; }

/* ── 待办清单卡片 ── */
.todo-card { background: #fff; border-radius: 14px; padding: 16px; margin-bottom: 10px; box-shadow: 0 1px 6px rgba(0,0,0,.04); border-left: 4px solid #e53935; }
.todo-card .deadline-badge { display: inline-block; background: #e53935; color: #fff; font-size: 11px; padding: 3px 10px; border-radius: 10px; margin-bottom: 8px; font-weight: 600; }
.todo-card .todo-title { font-size: 15px; font-weight: 600; line-height: 1.4; margin-bottom: 6px; }
.todo-card .todo-steps { font-size: 13px; color: #555; margin-top: 6px; }
.todo-card .todo-steps li { margin-bottom: 3px; margin-left: 18px; }
.section-title { font-size: 14px; font-weight: 700; color: #888; padding: 8px 4px 10px; text-transform: uppercase; letter-spacing: .5px; }
.section-title.urg { color: #c62828; }
.section-title.att { color: #e65100; }
.section-title.nor { color: #888; }

.empty { text-align: center; padding: 80px 20px; color: #bbb; }
.empty .icon { font-size: 48px; margin-bottom: 12px; }
.footer { text-align: center; padding: 16px; font-size: 11px; color: #ccc; }

/* ── Toast ── */
.toast { position: fixed; bottom: 80px; left: 50%; transform: translateX(-50%); background: #333; color: #fff; padding: 10px 20px; border-radius: 20px; font-size: 13px; opacity: 0; transition: opacity .3s; z-index: 200; pointer-events: none; }
.toast.show { opacity: 1; }
</style>
</head>
<body>

<div class="nav">
  <div class="nav-top">
    <h1>BUPT 通知助手</h1>
    <span class="time">__GENERATED_AT__</span>
  </div>
  <div class="nav-tabs">
    <div class="nav-tab active" onclick="switchTab('cards')">📋 通知卡片</div>
    <div class="nav-tab" onclick="switchTab('todos')">✅ 待办清单</div>
  </div>
</div>

<div class="stats-row">
  <div class="stat-chip urg"><div class="n">__URGENT__</div><div class="l">紧急</div></div>
  <div class="stat-chip att"><div class="n">__ATTENTION__</div><div class="l">关注</div></div>
  <div class="stat-chip nor"><div class="n">__NORMAL__</div><div class="l">普通</div></div>
  <div class="stat-chip"><div class="n">__TOTAL__</div><div class="l">总计</div></div>
</div>

<div class="filter-row" id="filterRow">
  <span class="filter-chip on" onclick="doFilter('all',this)">全部</span>
  <span class="filter-chip" onclick="doFilter('urgent',this)">🔴 紧急</span>
  <span class="filter-chip" onclick="doFilter('attention',this)">🟠 关注</span>
  <span class="filter-chip" onclick="doFilter('student',this)">🎓 学生</span>
</div>

<div class="main">
  <div class="view show" id="view-cards"></div>
  <div class="view" id="view-todos"></div>
</div>

<div class="footer">北京邮电大学 · 通知助手 · __GENERATED_AT__</div>
<div class="toast" id="toast"></div>

<script>
var DATA = __DATA_JSON__;
var currentTab = 'cards';
var currentFilter = 'all';

function toast(msg) {
  var t = document.getElementById('toast');
  t.textContent = msg; t.classList.add('show');
  setTimeout(function() { t.classList.remove('show'); }, 1500);
}

function switchTab(tab) {
  currentTab = tab;
  document.querySelectorAll('.nav-tab').forEach(function(el, i) {
    el.classList.toggle('active', (i === 0 && tab === 'cards') || (i === 1 && tab === 'todos'));
  });
  document.getElementById('view-cards').classList.toggle('show', tab === 'cards');
  document.getElementById('view-todos').classList.toggle('show', tab === 'todos');
  document.getElementById('filterRow').style.display = tab === 'cards' ? '' : 'none';
  if (tab === 'todos') renderTodos();
  else renderCards();
}

function doFilter(type, el) {
  currentFilter = type;
  document.querySelectorAll('.filter-chip').forEach(function(c) { c.classList.remove('on'); });
  el.classList.add('on');
  renderCards();
}

function toggleCard(el) { el.classList.toggle('open'); }

function renderCards() {
  var container = document.getElementById('view-cards');
  var cards = DATA.cards || [];
  if (!cards.length) { container.innerHTML = '<div class="empty"><div class="icon">📭</div>暂无通知</div>'; return; }

  var html = '';
  cards.forEach(function(card) {
    var a = card.analysis || {};
    var urgency = a.urgency || '普通';
    var cn = { '紧急':'urgent', '关注':'attention', '普通':'normal' }[urgency] || 'normal';
    if (currentFilter === 'urgent' && cn !== 'urgent') return;
    if (currentFilter === 'attention' && cn !== 'attention') return;
    if (currentFilter === 'student' && !a.student_relevant) return;

    var dls = (a.deadlines || []).map(function(d) { return d.label + ': ' + d.date; });
    var acts = (a.actions || []).map(function(act) { return '<li>'+act+'</li>'; }).join('');
    var title = card.title.length > 60 ? card.title.substring(0,60)+'...' : card.title;

    html += '<div class="card '+cn+'" onclick="toggleCard(this)">'+
      '<div class="row1">'+
        '<span class="badge bg-'+cn+'">'+urgency+'</span>'+
        '<span class="badge bg-type">'+(a.type||'未知')+'</span>'+
        (a.student_relevant ? '<span class="badge bg-student">学生</span>' : '')+
        '<span class="date">'+(card.date||'')+'</span>'+
      '</div>'+
      '<div class="title">'+title+'</div>'+
      (dls.length ? '<div class="dl"><i>⏰ '+dls.join(' / ')+'</i></div>' : '')+
      (acts ? '<div class="act"><ul style="padding-left:16px">'+acts+'</ul></div>' : '')+
      (a.summary ? '<div class="sum">📌 '+a.summary+'</div>' : '')+
      '<div class="card-detail"><b>标题：</b>'+card.title+'<br><br><b>正文：</b>'+(card.content||'(无正文)').substring(0,400)+'...</div>'+
    '</div>';
  });

  if (!html.trim()) html = '<div class="empty"><div class="icon">🔍</div>该分类下暂无通知</div>';
  container.innerHTML = html;
}

function renderTodos() {
  var container = document.getElementById('view-todos');
  var cards = DATA.cards || [];
  // 只取有截止日期的
  var todoCards = cards.filter(function(c) {
    var a = c.analysis || {};
    return a.deadlines && a.deadlines.length > 0;
  });

  if (!todoCards.length) {
    container.innerHTML = '<div class="empty"><div class="icon">✅</div>暂无待办事项</div>';
    return;
  }

  // 按紧急度分组
  var groups = { '紧急': [], '关注': [], '普通': [] };
  todoCards.forEach(function(card) {
    var a = card.analysis || {};
    var u = a.urgency || '普通';
    if (!groups[u]) groups[u] = [];
    groups[u].push(card);
  });

  var labels = { '紧急': { cls: 'urg', emoji: '🔴' }, '关注': { cls: 'att', emoji: '🟠' }, '普通': { cls: 'nor', emoji: '🟢' } };
  var html = '';

  ['紧急', '关注', '普通'].forEach(function(level) {
    var items = groups[level] || [];
    if (!items.length) return;
    var lb = labels[level];
    html += '<div class="section-title '+lb.cls+'">'+lb.emoji+' '+level+'事项 ('+items.length+')</div>';
    items.forEach(function(card) {
      var a = card.analysis || {};
      var dls = (a.deadlines || []).map(function(d) { return '<span class="deadline-badge">⏰ '+d.label+': '+d.date+'</span>'; }).join(' ');
      var acts = (a.actions || []).map(function(act) { return '<li>'+act+'</li>'; }).join('');
      html += '<div class="todo-card">'+
        dls+'<div class="todo-title">'+(a.summary || card.title)+'</div>'+
        (acts ? '<div class="todo-steps"><ol>'+acts+'</ol></div>' : '')+
      '</div>';
    });
  });

  if (!html.trim()) html = '<div class="empty"><div class="icon">✅</div>暂无待办事项</div>';
  container.innerHTML = html;
}

// ── Web Push ──
var API_BASE = window.location.origin;

function urlB64ToUint8Array(b64) {
  var padding = '='.repeat((4 - b64.length % 4) % 4);
  var raw = atob(b64.replace(/-/g, '+').replace(/_/g, '/') + padding);
  var arr = new Uint8Array(raw.length);
  for (var i = 0; i < raw.length; i++) arr[i] = raw.charCodeAt(i);
  return arr;
}

async function subscribePush() {
  if (!('serviceWorker' in navigator) || !('PushManager' in window)) {
    console.log('Push not supported');
    return;
  }

  try {
    var reg = await navigator.serviceWorker.ready;
    var vapidResp = await fetch(API_BASE + '/vapid-public-key');
    var vapidData = await vapidResp.json();

    var sub = await reg.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: urlB64ToUint8Array(vapidData.publicKey),
    });

    await fetch(API_BASE + '/subscribe', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(sub.toJSON()),
    });
    console.log('Push subscribed');
    localStorage.setItem('pushSubscribed', '1');
  } catch (e) {
    console.log('Push subscribe failed:', e);
    localStorage.setItem('pushSubscribed', '0');
  }
}

async function initSW() {
  if ('serviceWorker' in navigator) {
    var reg = await navigator.serviceWorker.register('sw.js');
    await reg.update();
    console.log('SW registered');

    // 自动订阅推送
    var subbed = localStorage.getItem('pushSubscribed');
    if (subbed !== '1' && Notification.permission !== 'denied') {
      var result = await Notification.requestPermission();
      if (result === 'granted') {
        await subscribePush();
        toast('🔔 通知已开启！截止日期前会收到提醒');
      }
    } else if (subbed === '1') {
      // 已订阅，确保 SW 拿到最新订阅
      subscribePush();
    }
  }
}

initSW();

// ── 默认展示待办清单 ──
switchTab('todos');

// install prompt
window.addEventListener('beforeinstallprompt', function(e) {
  e.preventDefault();
  window._installPrompt = e;
  setTimeout(function() { toast('💡 添加主屏幕 → 像 App 一样使用'); }, 3000);
});
</script>
</body>
</html>"""


def main():
    parser = argparse.ArgumentParser(description="生成 BUPT 通知仪表盘 HTML (PWA)")
    parser.add_argument("-i", "--input", default=os.path.join(DATA_DIR, "todos.json"),
                        help="输入 todos.json 路径")
    parser.add_argument("-o", "--output", default=os.path.join(DATA_DIR, "dashboard.html"),
                        help="输出 HTML 路径")
    args = parser.parse_args()

    if not os.path.exists(args.input):
        print(f"[!] 文件不存在: {args.input}", file=sys.stderr)
        print("[!] 请先运行 analyze_notices.py", file=sys.stderr)
        sys.exit(1)

    with open(args.input, "r", encoding="utf-8") as f:
        data = json.load(f)

    # 附加原文 content
    full_path = os.path.join(DATA_DIR, "notices_full.json")
    if os.path.exists(full_path):
        with open(full_path, "r", encoding="utf-8") as f:
            full_data = json.load(f)
        content_map = {n["url"]: n.get("content", "") for n in full_data.get("notices", [])}
        for card in data.get("cards", []):
            if "content" not in card:
                card["content"] = content_map.get(card.get("url", ""), "")

    # PWA manifest (内嵌 data URI)
    manifest = json.dumps({
        "name": "BUPT 通知助手",
        "short_name": "BUPT通知",
        "start_url": ".",
        "display": "standalone",
        "background_color": "#f0f2f5",
        "theme_color": "#1a237e",
        "icons": [],
    }, ensure_ascii=False)

    html = HTML_TEMPLATE
    html = html.replace("__GENERATED_AT__", data.get("generated_at", ""))
    html = html.replace("__URGENT__", str(data.get("urgent", 0)))
    html = html.replace("__ATTENTION__", str(data.get("attention", 0)))
    html = html.replace("__NORMAL__", str(data.get("normal", 0)))
    html = html.replace("__TOTAL__", str(data.get("total", 0)))
    html = html.replace("__DATA_JSON__", json.dumps(data, ensure_ascii=False))
    html = html.replace("__MANIFEST__", json.dumps(manifest, ensure_ascii=False))

    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(html)

    # 同时生成 Service Worker（Web Push 需要）
    sw_js = """self.addEventListener('push',function(e){
var d=e.data.json();
e.waitUntil(self.registration.showNotification(d.title||'BUPT通知',{
body:d.body||'',vibrate:[200,100,200],data:d.data||{},
requireInteraction:true
}));
});
self.addEventListener('notificationclick',function(e){
e.notification.close();
e.waitUntil(clients.openWindow('/'));
});
self.addEventListener('install',function(e){self.skipWaiting();});
self.addEventListener('activate',function(e){e.waitUntil(clients.claim());});
"""
    sw_path = os.path.join(os.path.dirname(args.output), "sw.js")
    with open(sw_path, "w", encoding="utf-8") as f:
        f.write(sw_js)

    print(f"[+] 移动端 PWA 仪表盘已生成: {args.output}")
    print(f"[+] Service Worker 已生成: {sw_path}")


if __name__ == "__main__":
    main()
