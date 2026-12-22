// Local-only long-term memory, habit view, routing analysis and answer feedback.
function getUser() {
  let id = ''
  try { id = localStorage.getItem('nioh.user') || '' } catch { id = '' }
  if (!id) {
    id = 'u-' + (globalThis.crypto?.randomUUID ? crypto.randomUUID() : Date.now().toString(36) + Math.random().toString(36).slice(2, 10))
    try { localStorage.setItem('nioh.user', id) } catch { /* localStorage may be unavailable */ }
  }
  return id
}
const profileCounts = obj => Object.entries(obj || {}).sort((a, b) => b[1] - a[1]).slice(0, 6).map(([k, v]) => k + ' ×' + v).join('、')
const profileJoin = obj => Object.entries(obj || {}).sort((a, b) => b[1] - a[1]).slice(0, 6).map(([k, v]) => k + ' ' + v + ' 次').join('、')

function addFeedback(result, r, session, turn) {
  if (!session || !turn) return
  const row = add(result, 'div', '', 'feedback')
  add(row, 'small', '这条回答对你有帮助吗？')
  const buttons = []
  for (const [verdict, label] of [['up', '有帮助'], ['down', '没帮助']]) {
    const button = add(row, 'button', label)
    button.onclick = async () => {
      buttons.forEach(b => { b.disabled = true })
      try {
        await api('feedback', { user: getUser(), session, turn, verdict })
        button.classList.add('chosen')
        add(row, 'small', verdict === 'up' ? '已记录：有帮助' : '已记录：没帮助', 'feedbackState')
      } catch {
        buttons.forEach(b => { b.disabled = false })
        add(row, 'small', '反馈失败，请稍后重试', 'feedbackState')
      }
    }
    buttons.push(button)
  }
}

function profileSection(title, lines) {
  const box = add($('profileBody'), 'div', '', 'profileBlock')
  add(box, 'h3', title)
  const list = add(box, 'ul')
  for (const line of lines) add(list, 'li', line)
}

function renderProfile(p) {
  const prefs = p.preferences || {}
  $('prefStyle').value = prefs.style || ''
  $('prefAmulet').checked = prefs.allow_amulet === false
  const summary = $('profileSummary')
  summary.replaceChildren()
  const prefParts = []
  if (prefs.style) prefParts.push('默认风格 ' + prefs.style)
  if (prefs.allow_amulet === false) prefParts.push('默认不带勾玉')
  if (prefs.allow_amulet === true) prefParts.push('默认带勾玉')
  if (prefs.graces?.length) prefParts.push('常用恩宠 ' + prefs.graces.join('、'))
  add(summary, 'p', prefParts.length ? '已记住偏好：' + prefParts.join('；') : '尚未设置偏好。可在下方控件设置，或直接说“记住我常玩忍者”“以后默认不要勾玉”“常用大黑天”。')
  if (p.last_build) {
    const last = p.last_build
    const parts = [last.goal, last.style, last.allow_amulet === false ? '不带勾玉' : '带勾玉']
    if (last.graces?.length) parts.push('带' + last.graces.join('、'))
    add(summary, 'p', '上次配装：' + parts.join(' · ') + '。说“老样子配一套”即可复用。')
  } else {
    add(summary, 'p', '还没有上次配装记录；完成一次配装试算后即可用“老样子”复用。')
  }
  const body = $('profileBody')
  body.replaceChildren()
  const habits = p.habits || {}
  profileSection('提取到的习惯', habits.total ? [
    '共记录 ' + habits.total + ' 轮问答，其中配装试算 ' + (habits.builds || 0) + ' 次。',
    habits.goals && Object.keys(habits.goals).length ? '常问目标：' + profileJoin(habits.goals) : '常问目标：暂无',
    habits.styles && Object.keys(habits.styles).length ? '常用风格：' + profileJoin(habits.styles) : '常用风格：暂无',
    habits.graces && Object.keys(habits.graces).length ? '常带恩宠：' + profileJoin(habits.graces) : '常带恩宠：暂无',
    habits.topics && Object.keys(habits.topics).length ? '高频主题：' + profileJoin(habits.topics) : '高频主题：暂无',
    habits.modes && Object.keys(habits.modes).length ? '回答方式：' + profileCounts(habits.modes) : ''
  ].filter(Boolean) : ['还没有足够记录；继续使用后会逐步提取。'])
  const routing = p.routing || {}
  const routeLines = ['共分析 ' + (routing.turns || 0) + ' 轮；模型路由请求 ' + (routing.requested || 0) + ' 次。']
  if (routing.used && Object.keys(routing.used).length) routeLines.push('路由去向：' + profileCounts(routing.used))
  routeLines.push('回退/未采用 ' + (routing.fallback || 0) + ' 次；本地意图接手 ' + (routing.local_intent || 0) + ' 次；联网补充 ' + (routing.online || 0) + ' 次。')
  for (const row of (routing.recent || []).slice(-5).reverse()) {
    routeLines.push((row.at || '').replace('T', ' ').replace('+00:00', ' UTC') + ' · ' + (row.topic || '—') + ' · ' + (row.mode || '—') + ' · 路由 ' + (row.router || '未调用') + (row.fallback ? ' · 回退' : ''))
  }
  profileSection('意图路由分析', routeLines)
  const feedback = p.feedback || {}
  const feedbackLines = ['有帮助 ' + (feedback.up || 0) + ' 次；没帮助 ' + (feedback.down || 0) + ' 次。']
  if (feedback.by_mode && Object.keys(feedback.by_mode).length) {
    feedbackLines.push('按回答方式：' + Object.entries(feedback.by_mode).map(([mode, v]) => mode + '（有帮助 ' + v.up + ' / 没帮助 ' + v.down + '）').join('；'))
  }
  if (feedback.by_tool && Object.keys(feedback.by_tool).length) {
    feedbackLines.push('按路由：' + Object.entries(feedback.by_tool).map(([tool, v]) => tool + '（有帮助 ' + v.up + ' / 没帮助 ' + v.down + '）').join('；'))
  }
  if (!feedback.up && !feedback.down) feedbackLines.push('还没有反馈；在回答下方点“有帮助 / 没帮助”即可。')
  profileSection('回答反馈', feedbackLines)
  profileSection('本机建议', p.suggestions || [])
  $('profileState').textContent = p.updated ? '更新于 ' + p.updated.replace('T', ' ').replace('+00:00', ' UTC') : ''
}

async function loadProfile() {
  try {
    renderProfile(await api('profile?user=' + encodeURIComponent(getUser())))
  } catch {
    $('profileSummary').textContent = '无法读取本机长期记忆，请稍后重试。'
  }
}

async function setProfile(patch) {
  $('profileState').textContent = '保存中…'
  try {
    renderProfile(await api('profile', { user: getUser(), action: 'set', ...patch }))
    $('profileState').textContent = '已保存'
  } catch {
    $('profileState').textContent = '保存失败'
    await loadProfile()
  }
}

async function openProfile() {
  tab(false)
  for (const id of ['welcome', 'history', 'compose', 'memory', 'debugPanel', 'gear']) $(id).hidden = true
  $('chat').classList.remove('active')
  $('gearTab').classList.remove('active')
  $('graph').classList.remove('active')
  $('debugTab').classList.remove('active')
  $('memoryTab').classList.add('active')
  $('profilePanel').hidden = false
  window.scrollTo(0, 0)
  await loadProfile()
}

$('memoryTab').onclick = openProfile
$('closeProfile').onclick = () => tab(false)
$('prefStyle').onchange = () => setProfile({ style: $('prefStyle').value })
$('prefAmulet').onchange = () => setProfile({ allow_amulet: $('prefAmulet').checked ? false : null })
$('clearProfile').onclick = async () => {
  if (!confirm('清除本机长期记忆（偏好、习惯、路由分析与反馈）？对话记录不受影响。')) return
  $('profileState').textContent = '清除中…'
  try {
    renderProfile(await api('profile', { user: getUser(), action: 'clear' }))
    $('profileState').textContent = '已清除'
  } catch {
    $('profileState').textContent = '清除失败'
  }
}
