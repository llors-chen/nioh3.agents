const $ = id => document.getElementById(id)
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
  $('status').textContent = s.pages+' 个 Wiki 页面　·　'+s.folders+' 个本地目录　·　'+s.relations+' 条关系'
  $('note').textContent = (s.model || '本地资料摘答')+'　·　快照 '+s.updated.slice(0,10)+'　·　可展开核对原文'
}).catch(() => $('status').textContent = '本地服务不可用')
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
  $('history').replaceChildren()
  $('ask').reset()
  tab(false)
  $('question').focus()
}
let queryId = 0
async function lookup() {
  const current = ++queryId
  const root = $('edges')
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
  const data = {question, source: $('source').value, required: $('required').value.split(/\s+/).filter(Boolean)}
  $('welcome').hidden = true
  $('examples').hidden = true
  $('send').disabled = true
  $('question').value = ''
  add($('history'),'p',question,'me')
  const result = add($('history'),'article','查阅资料中…')
  result.scrollIntoView()
  try {
    const r = await api('ask',data)
    result.textContent = ''
    add(result,'small',r.mode)
    add(result,'p',r.answer)
    r.sources.forEach((s,i) => {
      const d = add(result,'details','')
      add(d,'summary','['+(i+1)+'] '+s.title+'　'+s.section)
      add(d,'p',s.body)
      link(d,s)
    })
  } catch (err) { result.textContent = err.message || '请检查服务连接' }
  finally {
    $('send').disabled = false
    if (result.isConnected) result.scrollIntoView({block:'nearest'})
  }
}
$('reset').addEventListener('click', () => $('examples').hidden = false)
