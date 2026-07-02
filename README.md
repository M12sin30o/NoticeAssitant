# 北邮通知助手 (BUPT Notice Assistant)

自动抓取北京邮电大学信息门户通知，AI 分析提取待办事项，手机端卡片展示 + Web Push 推送。

## 功能概述

```
信息门户 → 爬虫抓取 → AI 分析 → 待办清单 → 手机推送
                                  ↘ 通知卡片（Web/PWA）
```

| 功能 | 说明 |
|------|------|
| **自动登录** | CAS 统一认证模拟，直连校园网不走代理 |
| **通知抓取** | 自动遍历列表页，抓取每条的详情正文 |
| **AI 分析** | DeepSeek 从正文中提取截止日期、操作事项、紧急度 |
| **通知总览** | 手机端卡片视图，支持按紧急/学生筛选 |
| **待办清单** | 只显示有截止日期的条目，勾选完成 |
| **手机推送** | Web Push API，截止前推送通知到手机 |
| **PWA** | 可添加到手机主屏幕，像原生 App 一样使用 |

## 项目结构

```
noticeAssistant/
├── crawl_notices.py      # 爬虫：CAS登录 + 列表 + 详情
├── analyze_notices.py    # AI 分析：DeepSeek 提取待办信息
├── build_dashboard.py    # 生成静态 HTML 仪表盘（旧版）
├── serve.py              # 推送服务器 + API + 静态文件
├── .env                  # 凭据（不提交 git）
├── .env.example          # 凭据模板
├── frontend/             # React + Tailwind 前端
│   ├── src/
│   │   ├── App.jsx               # 主应用
│   │   ├── components/
│   │   │   ├── NoticeOverview.jsx # 通知总览 + 筛选标签
│   │   │   ├── NoticeCard.jsx     # 通知卡片
│   │   │   ├── TodoList.jsx       # 待办清单
│   │   │   ├── BottomNav.jsx      # 底部导航栏
│   │   │   └── SyncButton.jsx     # 同步按钮
│   │   └── store.js              # 数据层
│   └── dist/                     # 构建产物
└── data/                 # 运行时数据（不提交 git）
    ├── notices_full.json # 通知列表 + 正文
    ├── todos.json        # AI 分析结果
    └── subscriptions.json# Web Push 订阅
```

## 快速开始

### 1. 安装依赖

```bash
# Python 依赖
pip install requests beautifulsoup4 pywebpush cryptography

# 前端依赖
cd frontend && npm install && cd ..
```

### 2. 配置凭据

复制 `.env.example` 为 `.env`，填入信息：

```
BUPT_USERNAME=你的学号
BUPT_PASSWORD="你的密码"
DEEPSEEK_API_KEY=sk-你的DeepSeekKey
```

### 3. 抓取 + 分析

```bash
# 抓取通知列表 + 详情正文
python crawl_notices.py --detail

# AI 分析通知，提取待办和截止日期
python analyze_notices.py

# 构建前端（如果改了 React 代码）
cd frontend && npx vite build && cd ..
```

### 4. 启动服务

```bash
python serve.py
```

- 电脑访问：`http://localhost:8899`
- 手机访问：`http://你的局域网IP:8899`（确保同一 WiFi）
- 手机允许通知 → 添加到主屏幕 → 像 App 一样使用

### 5. 一键管道（可选）

```bash
# 一键抓取 + 分析 + 构建
python crawl_notices.py --detail && python analyze_notices.py && cd frontend && npx vite build && cd ..
```

## 命令行参考

| 命令 | 说明 |
|------|------|
| `python crawl_notices.py` | 抓取通知列表（终端输出） |
| `python crawl_notices.py --detail` | 抓取列表 + 详情正文 |
| `python analyze_notices.py` | AI 分析，生成 `data/todos.json` |
| `python serve.py` | 启动 Web 服务器 |
| `python serve.py --push` | 启动 + 立即推送一次 |
| `python serve.py --push-only` | 仅推送一次后退出 |
| `cd frontend && npx vite` | 前端开发模式（热更新） |
| `cd frontend && npx vite build` | 构建生产版本 |

## 配色设计

| 用途 | 色值 |
|------|------|
| 页面大背景 | `#FDF8ED`（米色） |
| 主题色 / 按钮 | `#A3262A`（北邮红） |
| 卡片 | 纯白 + 阴影 + 米色边框 |
| 紧急 | 红色标签 `#FFEBEE` |
| 关注 | 橙色标签 |
| 图标 | 细线条 SVG（Line Art） |

## 技术栈

| 层 | 技术 |
|----|------|
| 爬虫 | Python + `requests` + `BeautifulSoup4` |
| AI 分析 | DeepSeek API（DashScope 百炼兼容模式） |
| 前端 | React 18 + Vite + Tailwind CSS |
| 推送 | Web Push API + `pywebpush` |
| 服务器 | Python `http.server` |

## 待办事项（项目规划）

- [x] CAS 模拟登录
- [x] 通知列表 + 详情正文抓取
- [x] DeepSeek AI 分析
- [x] 手机端卡片 + 待办清单 UI
- [x] Web Push 推送
- [ ] 定时任务（APScheduler / Cron）
- [ ] 增量更新（只抓新通知）
- [ ] GitHub Pages 部署
- [ ] 后台管理面板
