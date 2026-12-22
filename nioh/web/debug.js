// The browser holds the selected conversation only. Model text is never parsed as HTML.
const diagnostics=[]
const duration = ms => ms >= 1000 ? (ms/1000).toFixed(2)+' 秒' : (ms<0.01?'<0.01':ms.toFixed(2))+' ms'

function resetDiagnostics() {
  diagnostics.length=0
  $('debugTurn').replaceChildren()
  $('debugBody').replaceChildren()
}

function registerDiagnostic(article, question, data) {
  const index=diagnostics.push({article,data})-1
  if(index>=60) diagnostics[index-60].data=null
  $('debugTurn').add(new Option('第 '+(index+1)+' 轮　'+question.slice(0,80),String(index)))
  $('debugTurn').selectedIndex=index
  if(data) {
    const btn=add(article,'button','调试 · '+duration(data.totalMs),'inspect')
    btn.onclick=()=>openDiagnostics(index)
  }
  if(!$('debugPanel').hidden) showDiagnostic()
}

function openDiagnostics(index) {
  tab(false)
  for(const id of ['welcome','history','compose']) $(id).hidden=true
  $('chat').classList.remove('active')
  $('debugTab').classList.add('active')
  $('debugPanel').hidden=false
  if(index!==undefined) $('debugTurn').selectedIndex=index
  showDiagnostic()
  window.scrollTo(0,0)
}

function field(box,title,content) {
  const part=add(box,'section','','debugField')
  add(part,'h4',title)
  const text=typeof content==='string'?content:JSON.stringify(content,null,2)
  add(part,'pre',text==='{}'?'无参数':text)
}

function showDiagnostic() {
  const root=$('debugBody')
  root.replaceChildren()
  const current=diagnostics[$('debugTurn').selectedIndex]
  $('toAnswer').disabled=!current
  $('debugTurn').disabled=!diagnostics.length
  if(!current || !current.data) {
    const message=current?'此轮没有可用诊断，原回答仍可查看。':'先在对话中提问，完成后即可查看每一步的输入和返回。'
    add(root,'p',message,'debugEmpty')
    return
  }
  const data=current.data
  const metrics=add(root,'div','','metrics')
  for(const [label,value] of [['回答方式',data.mode],['服务耗时',duration(data.totalMs)],['自修正',data.corrections+' / 1 次']]) {
    const box=add(metrics,'div','')
    add(box,'small',label)
    add(box,'strong',value)
  }
  add(root,'p',data.fallback?'已回退 · '+data.fallback:'未触发回退',data.fallback?'rollback':'cleanRun')
  const policy=add(root,'details','','policy')
  add(policy,'summary','回退策略与自修正边界')
  const rules=add(policy,'ul','')
  for(const limit of data.limits) add(rules,'li',limit)
  if(data.context && Object.keys(data.context).length) {
    const ctx=add(root,'details','','policy')
    ctx.open=true
    add(ctx,'summary','上下文装配 · 系统提示词 / 工具定义 / 历史检索 / 预留缓冲')
    for(const [title,content] of Object.entries(data.context)) field(ctx,title,content)
  }
  const header=add(root,'div','','debugTitle')
  add(header,'h3','执行顺序')
  const expand=add(header,'button','展开全部')
  const steps=[]
  for(const [i,s] of data.steps.entries()) {
    const step=add(root,'details','','stage')
    steps.push(step)
    const top=add(step,'summary','')
    add(top,'span',String(i+1).padStart(2,'0'),'number')
    const title=add(top,'div','')
    add(title,'strong',s.stage)
    add(title,'code',s.tool)
    const status=add(top,'div','','stageTime')
    add(status,'span',s.state,s.state==='回退'||s.state==='未命中'?'on':'')
    add(status,'small',duration(s.ms))
    const meter=add(top,'progress','')
    meter.max=Math.max(0.01,data.totalMs)
    meter.value=s.ms
    meter.setAttribute('aria-label','本步骤耗时占比')
    const body=add(step,'div','','stageBody')
    field(body,'输入',s.input)
    field(body,'返回',s.output)
    step.open=s.state==='回退'
    step.ontoggle=()=>{expand.textContent=steps.every(row=>row.open)?'收起全部':'展开全部'}
  }
  expand.onclick=()=>{
    const next=!steps.every(step=>step.open)
    for(const step of steps) step.open=next
  }
}

$('debugTurn').onchange=showDiagnostic
$('debugTab').onclick=()=>openDiagnostics()
$('toAnswer').onclick=()=>{
  const turn=diagnostics[$('debugTurn').selectedIndex]
  tab(false)
  turn?.article.scrollIntoView({block:'start'})
}
