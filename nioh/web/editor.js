// A draft is isolated from the saved build until explicit confirmation.
let draft = [], options = [], recognized = [], reviewRows = []
let fixed = [], corrections = new Map()
let matchVersion = 0, imageVersion = 0
const targetSlot = () => $('editSlot').value
const targetStyle = () => $('style').value
const setError = text => { $('editError').textContent = text }
const setProgress = text => { $('editorState').textContent = text }
function fillItems() {
  const slot=targetSlot()
  const current=builds[targetStyle()][slot]
  const items=catalog.items.filter(d=>d.slots.includes(slot) && [targetStyle(),'通用'].includes(d.style))
  items.sort((a,b)=>Number(b.uid.startsWith('manual-'))-Number(a.uid.startsWith('manual-')) || (a.group+a.item).localeCompare(b.group+b.item,'zh-CN'))
  $('editItem').replaceChildren(new Option('选装备，或先识别截图',''))
  for(const d of items) $('editItem').add(new Option(d.group+' · '+d.item,d.uid))
  $('editItem').value=current?.id || (slot==='远程武器'?'':items.find(d=>d.uid.startsWith('manual-'))?.uid || '')
  changeItem()
}
function changeItem() {
  const old=builds[targetStyle()][targetSlot()]
  draft=old?.id===$('editItem').value ? structuredClone(old.rolls || []) : []
  corrections=new Map()
  fixed=[]
  options=[]
  $('picked').replaceChildren()
  $('locked').replaceChildren()
  $('rollQuery').value=''
  runMatch()
}
function openEditor(slot) {
  $('editSlot').replaceChildren(...catalog.slots.map(s=>new Option(s,s)))
  $('editSlot').value=slot
  $('rawLines').value=''
  $('editor').showModal()
  $('editor').scrollTop=0
  fillItems()
}
$('openImport').onclick=()=>openEditor('主武器')
$('closeEditor').onclick=()=>$('editor').close()
$('editor').onclose=()=>{
  imageVersion++
  matchVersion++
  recognized=[]
  reviewRows=[]
  $('shot').value=$('rawLines').value=''
  $('preview').hidden=true
  $('preview').width=1
  for(const id of ['review','picked','manual','itemHints','locked']) $(id).replaceChildren()
}
$('editSlot').onchange=fillItems
$('editItem').onchange=changeItem

function addOption(option, value) {
  setError('')
  if(draft.some(r=>r.key===option.key)) return setError('这条记录已选，可以直接改值。')
  draft.push({key:option.key,value:value ?? (option.high?'':option.low)})
  drawPicked()
}
function drawLocked() {
  const box=$('locked')
  box.replaceChildren()
  const d=byId.get($('editItem').value)
  if(!d) return
  if(!fixed.length) {
    add(box,'small',d.attrs.固有词条==='无'?'无固定词条':'固定词条待核实')
    return
  }
  add(box,'strong',targetSlot()==='副武器'?'固定词条 · 副武器不生效':'固定词条 · 名称已锁定')
  for(const f of fixed) {
    const row=add(box,'div','','fixedRow')
    const label=add(row,'div',f.name)
    if(!f.editable) {
      add(row,'strong',f.value)
      continue
    }
    add(label,'small','参考 '+f.value)
    const input=add(row,'input','')
    input.value=corrections.get(f.key) ?? f.value
    input.setAttribute('aria-label','校正 '+f.name)
    input.maxLength=12
    input.oninput=()=>corrections.set(f.key,input.value)
    add(row,'button','还原').onclick=()=>{
      corrections.delete(f.key)
      input.value=f.value
      for(const r of reviewRows) if(r.select.value===f.key) r.check.checked=false
      showCount()
    }
  }
}
function drawPicked() {
  const box=$('picked')
  box.replaceChildren()
  if(!draft.length) add(box,'small','可手选，也可从上方识别结果中勾选。')
  for(const roll of draft) {
    const opt=options.find(o=>o.key===roll.key)
    const row=add(box,'div','','rollRow')
    add(row,'span',opt?.label || '资料已变更，请移除此条')
    const input=add(row,'input','')
    input.value=roll.value
    input.disabled=!opt?.unit
    input.setAttribute('aria-label','实际数值')
    input.placeholder=opt?.unit || '无数值'
    input.maxLength=12
    input.oninput=()=>{ roll.value=input.value }
    add(row,'button','移除').onclick=()=>{draft=draft.filter(r=>r!==roll);drawPicked()}
  }
}
function drawManual() {
  const q=$('rollQuery').value.trim().split(/\s+/)
  const box=$('manual')
  box.replaceChildren()
  const found=options.filter(o=>q.every(t=>(o.category+o.label).includes(t)))
  if(!found.length) add(box,'small',options.length?'无匹配项，可在上方输入近似名称。':'请先选择装备。')
  for(const opt of found) {
    const button=add(box,'button','＋ '+opt.label)
    button.onclick=()=>addOption(opt)
  }
}
$('rollQuery').oninput=drawManual

function drawReview(lines) {
  const box=$('review')
  box.replaceChildren()
  reviewRows=[]
  for(const line of lines) {
    if(line.raw.trim()===byId.get($('editItem').value)?.item) continue
    const row=add(box,'div','','reviewLine')
    const confidence=recognized.find(r=>r.text===line.raw)?.confidence
    const heading=add(row,'label','')
    const check=add(heading,'input','')
    check.type='checkbox'
    check.onchange=showCount
    check.setAttribute('aria-label','采纳 '+line.raw)
    add(heading,'span',line.raw)
    if(confidence!==undefined) add(heading,'small','OCR '+confidence+'%')
    const best=line.candidates[0]
    if(!best) {
      check.disabled=true
      add(row,'small','未匹配，可修改原文再试')
      continue
    }
    const pair=add(row,'div','','candidate')
    const select=add(pair,'select','')
    select.setAttribute('aria-label','词条候选')
    for(const r of line.candidates) select.add(new Option(r.score+'% · '+r.label,r.key))
    const input=add(pair,'input','')
    input.value=line.value
    input.maxLength=12
    input.setAttribute('aria-label','识别数值')
    const note=add(row,'small','')
    function update() {
      const pick=line.candidates[select.selectedIndex]
      const opt=[...fixed,...options].find(o=>o.key===pick.key)
      input.placeholder=opt?.unit || '无数值'
      input.disabled=!opt?.unit
      if(input.disabled) input.value=''
      if(pick.fixed) {
        note.textContent='勾选后用此值替换固定词条，不重复添加。请核对正负号和单位。'
        return
      }
      note.textContent='名称相似度 '+pick.score+'% · '+(pick.fit?'原值符合参考':'请确认数值和单位')+' · 勾选后才导入'
    }
    select.onchange=update
    update()
    reviewRows.push({check,input,select})
  }
  showCount()
}
function showCount() {
  const n=reviewRows.filter(r=>r.check.checked).length
  $('saveRolls').textContent=reviewRows.length?'采纳 '+n+' 条并保存':'确认配装'
}

async function runMatch() {
  const current=++matchVersion
  setError('')
  setProgress('正在核对目录…')
  $('saveRolls').disabled=true
  $('manual').replaceChildren()
  $('itemHints').replaceChildren()
  drawReview([])
  const lines=$('rawLines').value.split(/\r?\n/).map(s=>s.trim()).filter(Boolean)
  if(lines.some(s=>secret.test(s))) {
    $('rawLines').value=''
    setProgress(warning)
    return
  }
  if(lines.length>60 || lines.some(s=>s.length>128)) return setProgress('请保留 60 行以内，每行最多 128 字。')
  const id=$('editItem').value
  try {
    const r=await api('match',{style:targetStyle(),slot:targetSlot(),id,lines})
    if(current!==matchVersion) return
    options=r.options
    fixed=r.fixed
    draft=draft.filter(row=>{
      if(!fixed.some(f=>f.key===row.key) || corrections.has(row.key)) return true
      corrections.set(row.key,row.value)
      return false
    })
    drawLocked()
    for(const hint of r.items) {
      const b=add($('itemHints'),'button',hint.item+' · '+hint.score+'%')
      b.onclick=()=>{ $('editItem').value=hint.id;changeItem() }
    }
    drawPicked()
    drawManual()
    drawReview(r.lines)
    setProgress(!id?'请确认装备名称。':lines.length?'勾选要校正或添加的词条。':'可直接手动选词条。')
    $('saveRolls').disabled=!id
    if(lines.length) $('itemHints').scrollIntoView({block:'start'})
  } catch { setProgress('匹配失败，请检查文字与位置。') }
}
$('matchLines').onclick=runMatch
$('rawLines').oninput=()=>{
  matchVersion++
  drawReview([])
  $('saveRolls').disabled=true
  setProgress('原文已变更，请重新匹配。')
}

async function readImage(file) {
  if(!file) return
  const current=++imageVersion
  if(!['image/png','image/jpeg','image/webp'].includes(file.type) || file.size>10*1024*1024)
    return setProgress('请选择 10 MB 以内的 PNG、JPG 或 WebP。')
  matchVersion++
  $('saveRolls').disabled=true
  $('preview').hidden=true
  $('rawLines').value=''
  drawReview([])
  recognized=[]
  setProgress('正在本机识别，首次加载可能需要几秒…')
  try {
    const res=await fetch('/api/ocr',{method:'POST',body:file})
    if(current!==imageVersion) return
    if(!res.ok) throw Error(res.status===422?warning:'识别失败，请裁出单件装备面板，或粘贴文字。')
    const result=await res.json()
    const image=await createImageBitmap(file)
    if(current!==imageVersion) { image.close(); return }
    const canvas=$('preview')
    const scale=Math.min(1,900/image.width,600/image.height)
    canvas.width=image.width*scale
    canvas.height=image.height*scale
    canvas.getContext('2d').drawImage(image,0,0,canvas.width,canvas.height)
    canvas.hidden=false
    image.close()
    recognized=result.lines
    $('rawLines').value=recognized.map(r=>r.text).join('\n')
    await runMatch()
    if(!recognized.length) setProgress('没有识别到文字，请换清晰截图或手动录入。')
  } catch (err) { if(current===imageVersion) setProgress(err.message) }
}
$('shot').onchange=()=>{readImage($('shot').files[0]);$('shot').value=''}
$('editor').ondragover=e=>e.preventDefault()
$('editor').ondrop=e=>{e.preventDefault();readImage(e.dataTransfer.files[0])}
$('editor').onpaste=e=>{
  if(e.clipboardData.files.length) {e.preventDefault();readImage(e.clipboardData.files[0])}
}
$('saveRolls').onclick=async()=>{
  const id=$('editItem').value
  const slot=targetSlot()
  const style=targetStyle()
  const old=builds[style][slot]
  const imported=reviewRows.filter(r=>r.check.checked).map(r=>({key:r.select.value,value:r.input.value}))
  const values=new Map(corrections)
  const accepted=new Map()
  for(const r of imported) {
    if(!fixed.some(f=>f.key===r.key)) continue
    if(accepted.has(r.key) && accepted.get(r.key)!==r.value)
      return setError('同一固定词条识别到不同数值，请只勾选一条。')
    accepted.set(r.key,r.value)
    values.set(r.key,r.value)
  }
  const rolls=[...draft,...imported.filter(r=>!accepted.has(r.key)),...[...values].map(([key,value])=>({key,value}))]
  if(reviewRows.length && !imported.length && !draft.length && !fixed.length) return setError('请勾选要采纳的词条，或手动添加。')
  if(new Set(rolls.map(r=>r.key)).size!==rolls.length) return setError('同一条记录重复，请取消重复选择。')
  if(rolls.some(r=>secret.test(r.value))) return setError(warning)
  if(old?.rolls?.length && old.id!==id && !confirm('确认替换原有装备及词条？')) return
  const choice={id,rolls,grace:old?.id===id?old.grace:''}
  const version=matchVersion
  $('saveRolls').disabled=true
  try {
    const r=await api('loadout',{style,choices:{[slot]:choice}})
    if(!$('editor').open || version!==matchVersion) return
    const mismatch=r.entries[0].rolls.filter(row=>!row.verified)
    if(mismatch.length&&!confirm('有 '+mismatch.length+' 条数值超出参考范围，将保留但不合计。继续吗？')) return
    builds[style][slot]=choice
    $('editor').close()
    drawGear()
  } catch {setError('请检查同名重复、正负号和单位。百分比需带 %，等级如 B+。')}
  finally { if(version===matchVersion) $('saveRolls').disabled=false }
}
