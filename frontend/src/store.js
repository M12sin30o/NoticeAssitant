// 数据持久化层 (localStorage + fetch API)

const TODOS_KEY = 'bupt_todos'
let cachedNotices = null

export async function loadNotices() {
  try {
    const resp = await fetch('/api/notices')
    if (resp.ok) {
      const data = await resp.json()
      cachedNotices = data.notices || []
      return cachedNotices
    }
  } catch { /* offline fallback */ }
  if (cachedNotices) return cachedNotices
  return getSampleNotices()
}

export function loadTodos() {
  try { return JSON.parse(localStorage.getItem(TODOS_KEY) || '[]') } catch { return [] }
}

export function saveTodos(todos) {
  localStorage.setItem(TODOS_KEY, JSON.stringify(todos))
}

function getSampleNotices() {
  return [
    {
      id: 1,
      title: '关于开展2026年本科品牌课程建设工作的通知',
      url: '#', date: '2026-05-12', source: '教务处',
      analysis: {
        category: '教务',
        deadlines: [{ label: '申报截止', date: '2026-06-15' }],
        actions: ['填写申报表', '提交至学院教务科'],
        urgency: '一般',
        summary: '6月15日前完成品牌课程申报',
      },
    },
    {
      id: 2,
      title: '关于举办第三十九届校园歌手大赛暨毕业歌会的通知',
      url: '#', date: '2026-05-11', source: '校团委',
      analysis: {
        category: '活动',
        deadlines: [{ label: '活动时间', date: '2026-06-10 18:30' }],
        actions: ['报名参赛'],
        urgency: '一般',
        summary: '6月10日校园歌手大赛',
      },
    },
    {
      id: 3,
      title: '关于推荐优秀研究生参加北京市级机关2026年暑期政务实习的通知',
      url: '#', date: '2026-05-11', source: '学生处',
      analysis: {
        category: '学工',
        deadlines: [{ label: '报名截止', date: '2026-05-18 17:00' }],
        actions: ['提交简历', '学院审核推荐'],
        urgency: '紧急',
        summary: '5月18日前提交政务实习报名',
      },
    },
    {
      id: 4,
      title: '关于开展教育智联网试验网平台工具使用培训的通知',
      url: '#', date: '2026-05-11', source: '信息化技术中心',
      analysis: {
        category: '讲座',
        deadlines: [{ label: '培训时间', date: '2026-05-15 14:00' }],
        actions: ['扫码报名', '按时参加培训'],
        urgency: '紧急',
        summary: '5月15日教育智联网平台培训',
      },
    },
    {
      id: 5,
      title: '关于田径场临时封闭的通知',
      url: '#', date: '2026-05-12', source: '体育部',
      analysis: {
        category: '生活',
        deadlines: [{ label: '封闭时间', date: '2026-05-15 14:20' }],
        actions: [],
        urgency: '一般',
        summary: '5月15-16日田径场临时封闭',
      },
    },
  ]
}
