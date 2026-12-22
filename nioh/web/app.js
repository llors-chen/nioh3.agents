const $ = id => document.getElementById(id)
let session = ''
const secret = /sk-[a-z0-9_-]{8,}|(?:api[_ -]?key|bearer|密钥)\s*[:=： ]\s*\S{6,}/i
const warning = '疑似密钥，已拦截。若为真密钥请更换，请勿在对话中输入密钥。'
const add = (parent, tag, text, cls = '') => {
  const el = document.createElement(tag)
  el.textContent = text
  el.className = cls
  parent.append(el)
  return el
}
async function api(path, data) {
  const res = await fetch('/api/' + path, data && {
    method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(data)
  })
  if (res.status === 422) throw Error(warning)
  if (res.status === 503) throw Error('请检查本机模型配置，勿在页面输入密钥。')
  if (!res.ok) throw Error(res.status === 400 ? '请检查输入，最多支持 8 个必含词。' : '请求失败，请稍后重试。')
  return res.json()
}
function link(parent, item) {
  if (!item.url.startsWith('https://www.niohwiki.com/mediawiki/')) return
  const a = add(parent,'a','查看 Wiki 原文 ↗')
  a.href = item.url
  a.target = '_blank'
  a.rel = 'noopener noreferrer'
}
api('status').then(s => {
  $('status').textContent = s.pages+' 个 Wiki 页面　·　'+s.equipment+' 条装备与守护灵资料　·　'+s.relations+' 条关系'
  $('note').textContent = (s.model || '本地资料摘答')+'　·　记住最近 '+s.history_turns+' 轮　·　新对话清空上下文'
  if (s.model.startsWith('deepseek')) $('note').textContent += '　·　问题、相关对话与 Wiki 证据将发送至 DeepSeek'
  if (s.equipment) $('term').value = '大天狗正家'
}).catch(err => $('status').textContent = err.message || '本地服务不可用')
function tab(graph) {
  $('network').hidden = !graph
  $('compose').hidden = $('history').hidden = graph
  $('welcome').hidden = graph || !!$('history').childElementCount
  $('graph').classList.toggle('active', graph)
  $('chat').classList.toggle('active', !graph)
  if (graph) lookup()
}
$('graph').onclick = () => tab(true)
$('chat').onclick = () => tab(false)
$('reset').onclick = () => {
  if (session) api('reset',{session}).catch(() => {})
  session = ''
  $('history').replaceChildren()
  $('ask').reset()
  tab(false)
  $('question').focus()
}
let queryId = 0
async function lookup() {
  const current = ++queryId
  const root = $('edges')
  if (secret.test($('term').value)) {
    $('term').value = ''
    root.textContent = warning
    return
  }
  root.textContent = '查询中…'
  try {
    const rows = await api('graph?q=' + encodeURIComponent($('term').value.trim()))
    if (current !== queryId) return
    root.textContent = rows.length ? '' : '没有相关节点，请换个关键词。'
    for (const row of rows) {
      const line = add(root,'div','','edge')
      for (const key of ['left','right']) {
        if (key === 'right') add(line,'small',row.relation+' →')
        add(line,'button',row[key]).onclick = () => {
          $('term').value = row[key]
          lookup()
          $('term').scrollIntoView({block:'center'})
        }
      }
      link(line,row)
    }
  } catch { root.textContent = '无法读取图谱' }
}
$('lookup').onsubmit = e => { e.preventDefault(); lookup() }
$('question').onkeydown = e => {
  if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
    e.preventDefault()
    $('ask').requestSubmit()
  }
}
for (const button of $('examples').children) button.onclick = () => {
  $('question').value = button.textContent
  $('ask').requestSubmit()
}
$('ask').onsubmit = async e => {
  e.preventDefault()
  const question = $('question').value.trim()
  if (!question || $('send').disabled) return
  const data = {question, session, source: $('source').value, required: $('required').value.split(/\s+/).filter(Boolean)}
  if (secret.test(question) || secret.test($('required').value)) {
    $('question').value = $('required').value = ''
    add($('history'),'article',warning)
    return
  }
  $('welcome').hidden = true
  $('examples').hidden = true
  $('send').disabled = true
  $('question').value = ''
  const bubble = add($('history'),'p','正在提问…','me')
  const result = add($('history'),'article','查阅资料中…')
  result.scrollIntoView()
  try {
    const r = await api('ask',data)
    if (!result.isConnected) {
      api('reset',{session:r.session}).catch(() => {})
      return
    }
    session = r.session
    bubble.textContent = question
    result.textContent = ''
    add(result,'small',r.mode)
    add(result,'p',r.answer)
    r.sources.forEach((s,i) => {
      const d = add(result,'details','')
      add(d,'summary','['+(i+1)+'] '+s.title+'　'+s.section)
      add(d,'p',s.body)
      link(d,s)
    })
  } catch (err) {
    bubble.remove()
    $('required').value = ''
    result.textContent = err.message || '请检查服务连接'
  }
  finally {
    $('send').disabled = false
    if (result.isConnected) result.scrollIntoView({block:'nearest'})
  }
}
$('reset').addEventListener('click', () => $('examples').hidden = false)
