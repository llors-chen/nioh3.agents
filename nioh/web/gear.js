let catalog, loadoutRequest=0, affixRequest=0
const builds={武士:{},忍者:{}}
try {
  const previous=JSON.parse(localStorage.getItem('nioh.gear.v1') || '{}')
  for (const style of Object.keys(builds)) if (previous[style]) builds[style]=previous[style]
} catch { $('buildState').textContent='本机配装读取失败' }
const byId=new Map()
$('gearTab').onclick=async () => {
  tab(false)
  $('chat').classList.remove('active')
  $('gearTab').classList.add('active')
  for(const id of ['compose','welcome','history','memory']) $(id).hidden=true
  $('gear').hidden=false
  if (catalog) return
  $('style').disabled=$('openImport').disabled=true
  try {
    catalog=await api('equipment')
    for(const build of Object.values(builds)) {
      for(const choice of Object.values(build)) {
        const upgrades=catalog.legacy[choice.id]
        if(!upgrades || !choice.rolls) continue
        const rows=[]
        for(const r of choice.rolls) {
          const key=upgrades[r.key] ?? r.key
          if(!key || rows.some(old=>old.key===key && old.value===r.value)) continue
          rows.push({key,value:r.value})
        }
        choice.rolls=rows
      }
    }
    catalog.items.push(...catalog.unnamed)
    for(const d of catalog.items) byId.set(d.uid,d)
    for(const tag of ['近战','饰品','远程','弓','火枪','大炮','头部','身体','手臂','腿部','足部'])
      $('tag').add(new Option(tag,tag))
    $('style').disabled=$('openImport').disabled=false
    drawGear()
    findAffixes()
  } catch { $('bonuses').textContent='装备目录暂不可用，请检查快照。' }
}
function graceLinks(panel,info) {
  if(info.note) add(panel,'p',info.note)
  const links=add(panel,'div','','links')
  link(links,info)
  if(info.guide) link(links,{url:info.guide})
}
function graceOptions(select,placeholder) {
  select.replaceChildren(new Option(placeholder,''))
  const groups=new Map()
  for(const name of catalog.graces) {
    const info=catalog.graceInfo[name]
    if(!groups.has(info.group)) {
      const group=add(select,'optgroup','')
      group.label=info.group
      groups.set(info.group,group)
    }
    groups.get(info.group).append(new Option(name,name))
  }
}
function drawGraceGuide(result) {
  const name=$('graceGuide').value
  const panel=$('graceInfo')
  panel.replaceChildren()
  if(!name) return
  const info=catalog.graceInfo[name]
  const equipped=result?.sets.find(s=>s.kind==='恩宠' && s.name===name)
  const count=equipped?.count || 0
  const available=result?.entries.filter(e=>!e.set).map(e=>e.slot) || []
  add(panel,'strong',name+' · '+info.group+'　实穿 '+count+' 件')
  add(panel,'p','选择无固定套装的装备后，可在槽位指定一种恩宠。实际掉落需核对周目和稀有度。')
  if(available.length) add(panel,'p','可指定位置　'+available.join('、'))
  for(const [n,txt] of Object.entries(info.tiers)) {
    const missing=Math.max(0,Number(n)-count-(result?.reduction || 0))
    add(panel,'div',n+' 件　'+txt+'　·　'+(missing?'还差 '+missing+' 件':'已激活'),missing?'off':'on')
  }
  graceLinks(panel,info)
}
function drawGear() {
  if(!catalog) return
  const style=$('style').value
  const build=builds[style]
  const guide=$('graceGuide')
  if(!guide.options.length) graceOptions(guide,'按周目查看恩宠与门槛')
  const prior=$('sets').value
  const sets=catalog.sets.filter(d=>d.style===style)
  $('sets').replaceChildren(new Option('按套装查看部件与效果',''))
  for (const d of sets) $('sets').add(new Option(d.item,d.item))
  $('sets').onchange=()=>{
    const panel=$('setInfo')
    panel.replaceChildren()
    const d=sets.find(s=>s.item===$('sets').value)
    if(!d) return
    for(const [key,value] of Object.entries(d.attrs)) add(panel,'div',key+'　'+value)
    link(add(panel,'div','','links'),d)
  }
  $('sets').value=sets.some(s=>s.item===prior)?prior:''
  $('sets').onchange()
  $('slots').replaceChildren()
  for(const slot of catalog.slots) {
    const card=add($('slots'),'div','','slot')
    const label=add(card,'label',slot)
    const select=add(label,'select','')
    select.setAttribute('aria-label',slot)
    select.add(new Option('未装备',''))
    const options=catalog.items.filter(d=>d.slots.includes(slot) && [style,'通用'].includes(d.style))
    options.sort((a,b)=>Number(b.uid.startsWith('manual-'))-Number(a.uid.startsWith('manual-')) || (a.group+a.item).localeCompare(b.group+b.item,'zh-CN'))
    for(const o of options) select.add(new Option(o.group+' · '+o.item,o.uid))
    select.value=build[slot]?.id || ''
    select.onchange=()=>{
      if (build[slot]?.rolls?.length && !confirm('更换装备会清除该位置已选词条，继续吗？')) {
        select.value=build[slot].id
        return
      }
      if (select.value) build[slot]={id:select.value}
      else delete build[slot]
      drawGear()
    }
    const d=byId.get(select.value)
    const chosen=build[slot]?.rolls || []
    const edit=add(card,'button',chosen.length?'编辑词条 · '+chosen.length:d?'编辑词条':'＋ 录入词条','editBtn')
    edit.onclick=()=>openEditor(slot)
    const recorded=add(card,'div','','recorded')
    recorded.dataset.slot=slot
    if (!d) continue
    const attrs=d.attrs
    if (attrs.套装) add(card,'strong','固定套装 · '+attrs.套装)
    else {
      const grace=add(card,'select','')
      grace.setAttribute('aria-label',slot+'恩宠')
      graceOptions(grace,'未指定恩宠')
      grace.value=build[slot].grace || ''
      grace.onchange=()=>{ build[slot].grace=grace.value; if(grace.value) guide.value=grace.value; evaluateBuild() }
    }
    if(slot==='副武器') add(card,'p','词条不生效，套装照常计数')
    for(const field of ['重量','坚忍度','特殊效果需求','参考能力值','崩解','接招'])
      if (attrs[field]) add(card,'small',field+' '+attrs[field]+'　')
    const source=add(card,'div','','links')
    add(source,'button','查此部位词条').onclick=()=>{
      $('tag').value=slot.includes('饰品')?'饰品':slot==='远程武器'?d.group:slot.endsWith('武器')?'近战':slot
      $('keyword').value=''
      findAffixes()
      $('filter').scrollIntoView({block:'center'})
    }
    link(source,d)
  }
  evaluateBuild()
}
$('style').onchange=drawGear
async function evaluateBuild() {
  const request=++loadoutRequest
  const style=$('style').value
  const panel=$('bonuses')
  try {
    const r=await api('loadout',{style,choices:builds[style]})
    if (request!==loadoutRequest) return
    try {
      localStorage.setItem('nioh.gear.v1',JSON.stringify(builds))
      $('buildState').textContent='配装已保存至此浏览器'
    } catch { $('buildState').textContent='浏览器未能保存，请不要刷新' }
    for(const box of document.querySelectorAll('.recorded')) {
      box.replaceChildren()
      const entry=r.entries.find(e=>e.slot===box.dataset.slot)
      if (!entry) continue
      if (!entry.fixed.length) add(box,'small',entry.fixedState==='none'?'无固定词条':'固定词条待核实')
      for(const f of entry.fixed) {
        const status=!entry.active?'未生效':f.source==='confirmed'?'已校正':'参考'
        add(box,'div','固定 · '+f.name+' '+f.value+' · '+status,entry.active?'innate':'off')
      }
      for(const roll of entry.rolls) {
        const status=!entry.active?' · 未生效':roll.verified?'':' · 超出表值'
        add(box,'div',roll.name+' '+roll.value+status,entry.active&&roll.verified?'on':'off')
      }
    }
    $('graceGuide').onchange=()=>drawGraceGuide(r)
    drawGraceGuide(r)
    panel.replaceChildren()
    add(panel,'strong','已装备 '+r.entries.length+' / 10　·　套装需求减免 '+r.reduction)
    add(panel,'h3','属性合计 · 含已激活套装与恩宠')
    if (!r.combined.length) add(panel,'small','尚无可合计的数值词条')
    for (const row of r.combined) add(panel,'div',row.name+'　'+row.sum+'　·　'+row.slots.join('、'))
    add(panel,'p','固定词条优先用校正值。套装与恩宠仅合计已识别的直接加成，威力点数单列。条件效果请看各组明细。')
    for(const s of r.sets) {
      add(panel,'h3',s.kind+' · '+s.name+'　实穿 '+s.count+' 件')
      add(panel,'small',s.slots.join('、'))
      for(const t of s.tiers) add(panel,'div',(t.active?'已激活':'差 '+t.missing+' 件')+'　'+t.pieces+' 件　'+t.effect,t.active?'on':'off')
      if(s.kind==='恩宠') graceLinks(panel,catalog.graceInfo[s.name])
    }
  } catch {
    if(request!==loadoutRequest) return
    panel.textContent='请编辑对应位置，移除旧版重复或不匹配的词条后重新保存。'
    $('buildState').textContent='配装待核对，尚未保存'
  }
}
async function findAffixes() {
  const current=++affixRequest
  const query=$('keyword').value.trim()
  if (secret.test(query)) {
    $('keyword').value=''
    $('count').textContent=warning
    return
  }
  const list=$('affixes')
  list.replaceChildren()
  try {
    const rows=await api('affixes',{tag:$('tag').value,query})
    if(current!==affixRequest) return
    $('count').textContent='找到 '+rows.length+' 条记录 · 可用空格组合关键词'
    for(const d of rows) {
      const row=add(list,'div','','affix')
      add(row,'span',d.affix+(d.similarity?' · 相似度 '+d.similarity+'%':''))
      add(row,'small',d.attrs.类型+' · '+d.attrs.适用部位)
      link(row,d)
    }
  } catch { $('count').textContent='词条查询失败，请重试。' }
}
$('tag').onchange=findAffixes
$('filter').onsubmit=e=>{ e.preventDefault();findAffixes() }
