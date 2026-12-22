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
  try {
    catalog=await api('equipment')
    catalog.items.push(...catalog.unnamed)
    for(const d of catalog.items) byId.set(d.uid,d)
    for(const tag of ['近战','饰品','远程','弓','火枪','大炮','头部','身体','手臂','腿部','足部'])
      $('tag').add(new Option(tag,tag))
    drawGear()
    findAffixes()
  } catch { $('bonuses').textContent='装备目录暂不可用，请检查快照。' }
}
function drawGear() {
  const style=$('style').value
  const build=builds[style]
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
    const edit=add(card,'button',chosen.length?'编辑词条 · '+chosen.length:'＋ 录入词条','editBtn')
    edit.onclick=()=>openEditor(slot)
    const recorded=add(card,'div','','recorded')
    recorded.dataset.slot=slot
    if (!d) continue
    const attrs=d.attrs
    if (attrs.套装) add(card,'strong',attrs.套装)
    else {
      const grace=add(card,'select','')
      grace.setAttribute('aria-label',slot+'恩宠')
      grace.add(new Option('未指定恩宠',''))
      for(const name of catalog.graces) grace.add(new Option(name,name))
      grace.value=build[slot].grace || ''
      grace.onchange=()=>{ build[slot].grace=grace.value; evaluateBuild() }
    }
    add(card,'p',slot==='副武器'?'武器词条未生效，套装照常计数':'固有参考 · '+(attrs.固有词条 || '未核实'))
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
      for(const roll of entry.rolls) {
        const status=!entry.active?' · 未生效':roll.verified?'':' · 超出表值'
        add(box,'div',roll.name+' '+roll.value+status,entry.active&&roll.verified?'on':'off')
      }
    }
    panel.replaceChildren()
    add(panel,'strong','已装备 '+r.entries.length+' / 10　·　套装需求减免 '+r.reduction)
    add(panel,'h3','已录入词条 · 同名同单位合计')
    if (!r.totals.length) add(panel,'small','尚无可合计的数值词条')
    for (const row of r.totals) add(panel,'div',row.name+'　'+row.sum+'　·　'+row.slots.join('、'))
    add(panel,'p','仅合计已确认且符合目录范围的数值。副武器、固有参考、等级、套装和未核实数值不计入。原始加总不代表最终战斗增益。')
    for(const s of r.sets) {
      add(panel,'h3',s.name+'　'+s.count+' 件')
      for(const t of s.tiers) add(panel,'div',(t.active?'已激活':'未达成')+'　'+t.pieces+' 件　'+t.effect,t.active?'on':'off')
    }
  } catch { panel.textContent='配装无效，请核对风格与位置。' }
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
