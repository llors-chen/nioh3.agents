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
  const guide = ['https://gamewith.jp/nioh3/540728','https://gamewith.jp/nioh3/540722','https://gamewith.jp/nioh3/544574'].includes(item.url)
  const catalog = item.url.startsWith('https://github.com/lylarcher/Nioh3EquipmentAffixEditor/blob/')
  const web = item.source === 'web' && /^https?:\/\//.test(item.url || '')
  if (!guide && !catalog && !web && !item.url.startsWith('https://www.niohwiki.com/mediawiki/')) return
  const a = add(parent,'a',guide ? 'GameWith ↗' : catalog ? '词条库 v2.21 ↗' : web ? '网页原文 ↗' : '查看 Wiki 原文 ↗')
  a.href = item.url
  a.target = '_blank'
  a.rel = 'noopener noreferrer'
  if (item.wiki_url) link(parent,{url:item.wiki_url})
}
api('status').then(s => {
  $('status').textContent = s.pieces+' 件装备　·　'+s.affixes+' 条词条记录　·　'+s.relations+' 条关系'
  $('note').textContent = (s.model || '本地资料摘答')+'　·　历史本地保存　·　最近 '+s.history_turns+' 轮参与追问'
  if (s.model.startsWith('deepseek')) $('note').textContent += '　·　问题、相关对话与 Wiki 证据将发送至 DeepSeek'
  if (s.equipment) $('term').value = '大天狗正家'
}).catch(err => $('status').textContent = err.message || '本地服务不可用')
function tab(graph) {
  $('debugPanel').hidden=true
  $('debugTab').classList.remove('active')
  $('profilePanel').hidden=true
  $('memoryTab').classList.remove('active')
  $('gear').hidden = true
  $('gearTab').classList.remove('active')
  $('memory').hidden = graph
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
  session = ''
  localStorage.removeItem('nioh.current')
  $('threads').value = ''
  $('forget').hidden = true
  $('history').replaceChildren()
  resetDiagnostics()
  $('ask').reset()
  $('source').onchange()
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
$('source').onchange=()=>{
  const free=$('source').value==='free'
  $('required').disabled=free
  $('required').placeholder=free?'不检索本地资料':'必含词，空格分隔'
  $('online').disabled=$('source').value!=='all'
}
$('ask').onsubmit = async e => {
  e.preventDefault()
  const question = $('question').value.trim()
  if (!question || $('send').disabled) return
  const data = {question, session, user: getUser(), source: $('source').value, required: $('required').disabled ? [] : $('required').value.split(/\s+/).filter(Boolean), online: $('online').checked && $('source').value==='all'}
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
  const result = add($('history'),'article','正在检索本地资料并核对出处…')
  result.scrollIntoView()
  try {
    const r = await api('ask',data)
    if (!result.isConnected) return
    session = r.session
    bubble.textContent = question
    renderTurn(result,r,question,$('history').querySelectorAll('article').length)
    const threads = saved()
    if (!threads.includes(session)) threads.unshift(session)
    localStorage.setItem('nioh.threads',JSON.stringify(threads))
    localStorage.setItem('nioh.current',session)
    await listThreads()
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

// Only construct known DOM elements. Model output and historical text are untrusted.
function inlineText(parent, text) {
  for(const part of text.split(/(\*\*[^*\n]+\*\*|\[\d+\])/g)) {
    if(part.startsWith('**') && part.endsWith('**')) add(parent,'strong',part.slice(2,-2))
    else if(/^\[\d+\]$/.test(part)) add(parent,'sup',part)
    else parent.append(document.createTextNode(part))
  }
}
function renderAnswer(result, answer) {
  const box=add(result,'div','','answer')
  const lines=answer.trim().split(/\r?\n/).map(s=>s.trim())
  const cells=s=>s.replace(/^\||\|$/g,'').split('|').map(t=>t.trim())
  let list
  for(let i=0;i<lines.length;i++) {
    const line=lines[i]
    const point=line.match(/^([-*•]|\d+[.)、])\s+(.+)/)
    if(point) {
      const type=/^\d/.test(point[1])?'ol':'ul'
      if(list?.localName!==type) {
        list=add(box,type,'')
        if(type==='ol') list.start=parseInt(point[1],10)
      }
      inlineText(add(add(list,'li',''),'p',''),point[2])
      continue
    }
    list=null
    if(!line) continue
    const next=lines[i+1] || ''
    if(line.includes('|') && next.includes('|') && cells(next).every(s=>/^:?-{2,}:?$/.test(s))) {
      const table=add(add(box,'div','','comparison'),'table','')
      const row=(s,tag)=>{
        const tr=add(table,'tr','')
        for(const value of cells(s)) inlineText(add(tr,tag,''),value)
      }
      row(line,'th')
      i++
      while(lines[i+1]?.includes('|')) row(lines[++i],'td')
      continue
    }
    if(/^#{1,6}\s/.test(line)) {
      inlineText(add(box,'h3',''),line.replace(/^#+\s+/,''))
      continue
    }
    const legacy=line.match(/^【([^】]+)】(.+)/)
    if(legacy) {
      add(box,'h3',legacy[1])
      for(const fact of legacy[2].split('；')) inlineText(add(box,'p',''),fact)
      continue
    }
    if(/^---+$/.test(line)) continue
    const parts=line.length>105 ? line.split(/(?<=[。！？])(?!(?:\s*\[\d+\]))/) : [line]
    for(const part of parts) if(part.trim()) inlineText(add(box,'p',''),part)
  }
}

function renderTurn(result,r,question=r.question,turn=0) {
  result.textContent = ''
  add(result,'small',r.mode)
  registerDiagnostic(result,question,r.debug)
  renderAnswer(result,r.answer)
  if (r.basis || r.trace) {
    const trace = add(result,'details','','trace')
    add(trace,'summary','回答依据')
    if (r.basis) add(trace,'pre',JSON.stringify(r.basis,null,2),'basis')
    else for (const text of r.trace) add(trace,'div',text)
  }
  r.sources.forEach((s,i) => {
    const d = add(result,'details','')
    add(d,'summary','['+(i+1)+'] '+s.title+'　'+s.section)
    add(d,'p',s.body)
    link(d,s)
  })
  if (turn) addFeedback(result,r,session,turn)
}
function saved() {
  try { return JSON.parse(localStorage.getItem('nioh.threads') || '[]') }
  catch { return [] }
}
async function listThreads() {
  const all = saved()
  const labels = await Promise.all(all.map(token =>
    api('history',{session:token,preview:true}).then(rows => rows[0]?.question.slice(0,36))))
  $('threads').replaceChildren(new Option('历史对话',''))
  labels.forEach((label,i) => {
    if (label) $('threads').add(new Option(label,all[i]))
  })
  $('threads').value=session
  $('forget').hidden=!session
}
async function restore(token) {
  if (!token) return $('reset').click()
  session=token
  const rows=await api('history',{session})
  if (session!==token) return
  if (!rows.length) return $('reset').click()
  localStorage.setItem('nioh.current',session)
  $('history').replaceChildren()
  resetDiagnostics()
  rows.forEach((turn,index) => {
    add($('history'),'p',turn.question,'me')
    renderTurn(add($('history'),'article',''),turn,turn.question,index+1)
  })
  $('welcome').hidden=$('examples').hidden=true
  $('forget').hidden=false
  if(!$('debugPanel').hidden) showDiagnostic()
  else $('history').lastChild.scrollIntoView({block:'nearest'})
}
$('threads').onchange=()=>restore($('threads').value)
$('forget').onclick=async () => {
  if (!session || !confirm('永久删除这段本地对话？')) return
  const current=session
  await api('reset',{session:current})
  localStorage.setItem('nioh.threads',JSON.stringify(saved().filter(t=>t!==current)))
  $('reset').click()
  await listThreads()
}
const initial=localStorage.getItem('nioh.current')
window.addEventListener('DOMContentLoaded',()=>{
  if(!saved().length) return
  listThreads().then(() => {
    if (initial && !session && !$('history').childElementCount) {
      $('threads').value=initial
      return restore(initial)
    }
  }).catch(()=> $('status').textContent='历史读取失败，请刷新重试')
})
