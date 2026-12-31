(async()=>{
 if(window.__turnKit)return 'installed';
 const scripts=[...document.scripts].filter(s=>/^app:\/\/-\/assets\/[\w.-]+\.js$/.test(s.src));
 let host;
 for(const s of scripts.reverse()){
   if(s.type!=='module'&&scripts.some(x=>x.type==='module'))continue;
   try{
     const cache=(await import(s.src)).__webpack_require__?.c;
     if(!cache)continue;
     for(const entry of Object.values(cache)){
       const e=entry?.exports;
       if(e&&Object.hasOwn(e,'appServices')&&e.appServices?.appServerManagers){host=e.appServices;break}
     }
     if(host)break;
   }catch{}
 }
 if(!host)return 'waiting';
 const lang=Math.max(0,['zh','en','ja','ko','es'].indexOf((document.documentElement.lang||navigator.language||'en').toLowerCase().split('-')[0])+1);
 let index=lang?lang-1:1;
 if(typeof initialLanguage==='string')index=['zh','en','ja','ko','es'].indexOf(initialLanguage);
 if(index<0)index=1;
 const translations=new Map([
 [
  "↶ 撤回本轮",
  "↶ Rewind",
  "↶ 巻き戻す",
  "↶ 되돌리기",
  "↶ Retroceder"
 ],
 [
  "删除单条",
  "Delete",
  "削除",
  "삭제",
  "Eliminar"
 ],
 [
  "✂ 删此后",
  "✂ Trim after",
  "✂ 以降を削除",
  "✂ 이후 삭제",
  "✂ Recortar"
 ],
 [
  "多选",
  "Select",
  "複数選択",
  "선택",
  "Seleccionar"
 ],
 [
  "✓ 已选",
  "✓ Selected",
  "✓ 選択中",
  "✓ 선택됨",
  "✓ Seleccionado"
 ],
 [
  "取消多选",
  "Clear selection",
  "選択解除",
  "선택 해제",
  "Cancelar selección"
 ],
 [
  "取消",
  "Cancel",
  "キャンセル",
  "취소",
  "Cancelar"
 ],
 [
  "确认删除",
  "Delete",
  "削除する",
  "삭제 확인",
  "Confirmar"
 ],
 [
  "删除中…",
  "Deleting…",
  "削除中…",
  "삭제 중…",
  "Eliminando…"
 ],
 [
  "删除本轮及后续所有轮次",
  "Delete this turn and all later turns",
  "このターン以降を削除",
  "현재 턴부터 모두 삭제",
  "Eliminar desde este turno"
 ],
 [
  "保留本轮，删除后续整轮",
  "Keep this turn and remove later turns",
  "次のターンから削除",
  "다음 턴부터 삭제",
  "Conservar este turno y eliminar los siguientes"
 ],
 [
  "删除一条本地消息（含附图），保留后续轮次",
  "Delete this message and its images only",
  "このメッセージと添付画像のみ削除",
  "이 메시지와 첨부 이미지만 삭제",
  "Eliminar solo este mensaje y sus imágenes"
 ],
 [
  "选择若干条，统一删除",
  "Select multiple messages",
  "複数のメッセージを選択",
  "여러 메시지 선택",
  "Seleccionar varios mensajes"
 ],
 [
  "确认截断历史",
  "Trim history?",
  "履歴を削除しますか？",
  "기록을 삭제할까요?",
  "¿Recortar historial?"
 ],
 [
  "不会撤销文件改动，无法通过此按钮恢复。",
  "File changes remain. This action cannot be undone here.",
  "ファイルの変更は残ります。元に戻せません。",
  "파일 변경은 유지되며 되돌릴 수 없습니다.",
  "Los archivos no cambian. Esta acción no se puede deshacer."
 ],
 [
  "保留这一整轮，删除之后的",
  "Keep this turn. Delete later turns: ",
  "次のターン以降を削除：",
  "다음 턴부터 삭제: ",
  "Turnos posteriores que se eliminarán: "
 ],
 [
  "从这一轮开始删除，共",
  "Delete from this turn, including it. Turns: ",
  "このターンから削除：",
  "현재 턴부터 삭제: ",
  "Turnos que se eliminarán desde este: "
 ],
 [
  "删除所选 ",
  "Delete selected · ",
  "選択削除 · ",
  "선택 삭제 · ",
  "Eliminar selección · "
 ],
 [
  "删除 ",
  "Delete · ",
  "削除 · ",
  "삭제 · ",
  "Eliminar · "
 ],
 [
  "你",
  "You",
  "あなた",
  "사용자",
  "Tú"
 ],
 [
  "助手",
  "Assistant",
  "アシスタント",
  "도우미",
  "Asistente"
 ],
 [
  "附图随消息移除，原图文件和本地备份保留。将临时归档再恢复一次，其他回复中的引用仍会保留。",
  "Attached images leave the chat. Original files, backups and quotes remain. The chat will briefly be archived and restored.",
  "添付画像も削除します。元ファイル、バックアップ、引用は残ります。一時的にアーカイブして復元します。",
  "첨부 이미지도 삭제됩니다. 원본, 백업과 인용은 남습니다. 대화를 잠시 보관한 뒤 복원합니다.",
  "Se quitan los adjuntos. Se conservan originales, copias y citas. El chat se archivará y restaurará brevemente."
 ],
 [
   "TurnKit 0.6.9 Batch RC6 已加载 · 仅支持本地会话",
   "TurnKit 0.6.9 Batch RC6 · Local chats only",
   "TurnKit 0.6.9 Batch RC6 · ローカルのみ",
   "TurnKit 0.6.9 Batch RC6 · 로컬 전용",
   "TurnKit 0.6.9 Batch RC6 · Solo chats locales"
 ]
].map(row=>[row[0],row]));
 const L=k=>translations.get(k)?.[index]??k;
 let pending;
 const ask=(op,x,token)=>new Promise((resolve,reject)=>{
  if(pending)return reject(Error('有操作正在处理'));
  const seq=crypto.randomUUID();
  pending={seq,q:{op,x,token,seq},resolve,reject};
  setTimeout(()=>{if(pending?.seq===seq){pending=null;reject(Error('与启动器通信超时，请核对聊天'))}},180000)
 });
 let localIds=new Set();
 const candidates=new Set();
 window.__turnKit={
  allow(ids){
   const next=new Set(ids);
   if(next.size===localIds.size&&ids.every(id=>localIds.has(id)))return;
   localIds=next;
   for(const [el,bar] of bars)if(!localIds.has(identify(el)?.id)){bar.remove();bars.delete(el)}
   for(const [key,x] of picked)if(!localIds.has(x.id))picked.delete(key);
   scan();renderTray()
  },
  sync(code,stop){
   if(stop&&!busy&&!pending){
    stopPrevious();observer.disconnect();clearTimeout(timer);
    for(const bar of bars.values())bar.remove();
    bars.clear();picked.clear();tray?.remove();style.remove();document.querySelector('.tk-msg')?.remove();
    delete window.__turnKit;return {stopped:true}
   }
   const next=['zh','en','ja','ko','es'].indexOf(code);
   if(!busy&&!pending&&next>=0&&next!==index){
    index=next;
    for(const b of bars.values())b.remove();
    bars.clear();scan();renderTray();
    document.querySelector('.tk-msg')?.remove()
   }
   return {alive:true,ids:[...candidates].slice(0,10),busy:busy||!!pending,request:this.poll()}
  },
  poll(){if(!pending?.q)return null;const q=pending.q;pending.q=null;return q},
  reply(seq,r){if(seq!==pending?.seq)return;const p=pending;pending=null;r.error?p.reject(Error(r.error)):p.resolve(r)}
 };
 const picked=new Map();
 let tray;
 function renderTray(){
  for(const b of bars.values()){
   const btn=b.lastElementChild,on=picked.has(b.dataset.tk);
   if(btn){btn.textContent=on?L('✓ 已选'):L('多选');btn.setAttribute('aria-pressed',String(on))}
  }
  tray?.remove();
  if(!picked.size)return;
  tray=document.createElement('div');tray.className='tk-bar tk-tray';
  for(const [title,action] of [[L('取消多选'),()=>{picked.clear();renderTray()}],[L('删除所选 ')+picked.size+(index===0?' 条':''),()=>{
   const pair=[...bars].find(([el,b])=>picked.has(b.dataset.tk)&&el.isConnected);
   if(!pair)return show('请回到已选消息附近操作');
   cut(pair[0],picked.get(pair[1].dataset.tk),'batch')
  }]]){
   const btn=document.createElement('button');btn.textContent=title;btn.onclick=e=>{if(e.isTrusted&&!busy)action()};tray.append(btn)
  }
  document.body.append(tray)
 }
 function select(x){
  if(busy)return;
  if(picked.has(x.key))picked.delete(x.key);
  else{
   if(picked.size&&picked.values().next().value.id!==x.id)return show('请先取消另一会话的多选');
   if(picked.size>=50)return show('一次最多 50 条');
   picked.set(x.key,x)
  }
  renderTray()
 }
 function previewLine(e){
  const who=e.phase==='answer'?(index===0?'你的关联回答':'Your linked answer'):e.role==='user'?L('你'):e.phase==='question'?(index===0?'交互提问':'Question'):e.phase==='commentary'?(index===0?'助手进度':'Progress'):e.phase==='final_answer'?(index===0?'最终回复':'Final reply'):L('助手');
  return (index===0?'第 ':'#')+e.num+(index===0?' 轮 · ':' · ')+who+'\n'+(index===0?e.text:e.text.replace(/^【含 (\d+) 张图片，整条删除】/,'[🖼 × $1] '))
 }
 function confirmHere(title,lines,note,choices=null){
  return new Promise(resolve=>{
   const dlg=document.createElement('dialog');dlg.className='tk-dialog';
   function add(tag,text,parent=dlg){const e=document.createElement(tag);e.textContent=text;parent.append(e);return e}
   add('strong',title);const body=add('section','');
   const extras=[];
   const progress=choices?.others.filter(row=>row.phase==='commentary')||[];
   const canAll=progress.length>0&&lines.length+progress.length<=50;
   if(choices?.others.length){
    const count=choices.others.length;
    const banner=add('div','');banner.className='tk-more-info';dlg.insertBefore(banner,body);
    banner.textContent=index===0
     ?(progress.length?'这些轮次还有 '+progress.length+' 条折叠在“用时”里的助手进度，默认保留。'+(canAll?'勾选下面的选项可一并删除；未选中的最终回复会保留。':'可在下方逐项勾选。'):'这些轮次还有 '+count+' 条未选中的相关消息，默认保留，可在下方逐项勾选。')
     :(progress.length?'There are '+progress.length+' progress updates inside “time spent” groups. They are kept unless you tick the option below; unselected final replies stay.':'There are '+count+' other related messages. They are kept unless you tick them below.');
   }
   for(const l of lines)add('p',l,body);
   if(choices?.others.length){
    const details=add('details','',body);body.prepend(details);
    let all;
    if(canAll){
      const group=add('label','');dlg.insertBefore(group,body);
      all=add('input','',group);all.type='checkbox';all.className='tk-all-progress';
      add('span',index===0?'同时删除这些轮次里折叠在“用时”中的助手进度，共删除 '+(lines.length+progress.length)+' 条；未选的最终回复保留':'Also delete the folded assistant progress in these turns ('+(lines.length+progress.length)+' total); unselected final replies stay',group);
      all.onchange=()=>{
       const boxes=extras.filter(([,row])=>row.phase==='commentary');
       for(const [box] of boxes)box.checked=all.checked;
       boxes[0][0].onchange()
      }
    }
    add('summary',index===0?'查看其他消息 · 默认保留，勾选后一起删除':'Review other messages · Check to include',details);
    for(const row of choices.others){
     const label=add('label','',details);
     const input=add('input','',label);input.type='checkbox';
     add('span',previewLine(row),label);extras.push([input,row]);
     input.onchange=()=>{
      const total=extras.filter(([c])=>c.checked).length;
      if(all){const done=extras.filter(([c,row])=>c.checked&&row.phase==='commentary').length;all.checked=done===progress.length;all.indeterminate=done>0&&done<progress.length}
      for(const [c] of extras)c.disabled=!c.checked&&total+lines.length>=50;
      ok.textContent=total?(index===0?'确认删除 '+(lines.length+total)+' 条':'Delete '+(lines.length+total)):L('确认删除')
     };
     input.disabled=lines.length>=50
    }
   }
   add('small',note+(extras.length?(index===0?' 勾选的消息一并删除，选空的轮次连同工具记录移除。':' Checked messages and the tool history of emptied turns will be removed.'):''));
   const foot=add('footer','');
   function finish(ok){dlg.close();dlg.remove();resolve(ok)}
   dlg.oncancel=e=>{e.preventDefault();finish(false)};
   add('button',L('取消'),foot).onclick=()=>finish(false);
   const ok=add('button',L('确认删除'),foot);
   ok.onclick=e=>{
    if(!e.isTrusted)return;
    if(choices)choices.extra=extras.filter(([c])=>c.checked).map(([,row])=>row);
    finish(true)
   };
   document.body.append(dlg);dlg.showModal()
  })
 }
 let stopPrevious=()=>{};
 function remember(id,entries){
  stopPrevious();scan();
  function scrollBox(el){
   for(let p=el.parentElement;p;p=p.parentElement)
    if(/auto|scroll/.test(getComputedStyle(p).overflowY)&&p.scrollHeight>p.clientHeight)return p;
   return document.scrollingElement
  }
  const anchors=[];
  for(const [el] of bars){
   const x=identify(el);
   if(!el.isConnected||x?.id!==id||entries.some(e=>e.turn===x.turn&&(!x.item||!e.item||x.item===e.item)&&x.user===(e.role==='user')))continue;
   const rect=el.getBoundingClientRect();
   if(!rect.height||rect.bottom<0||rect.top>=innerHeight)continue;
   const box=scrollBox(el),root=box===document.scrollingElement;
   const y=rect.top-(root?0:box.getBoundingClientRect().top);
   if(y+rect.height<=0||y>=box.clientHeight)continue;
   anchors.push({key:x.key,el,y,score:y<0?-y+20:y})
  }
  if(!anchors.length)return ()=>{};
  anchors.sort((a,b)=>a.score-b.score);
  let stopped=false,frame,expiry=performance.now()+15000;
  const events=['wheel','touchstart','keydown','pointerdown'];
  function stop(){
   stopped=true;cancelAnimationFrame(frame);
   for(const ev of events)window.removeEventListener(ev,stop,true)
  }
  stopPrevious=stop;
  for(const ev of events)window.addEventListener(ev,stop,true);
  function hold(){
   if(stopped||performance.now()>expiry)return stop();
   for(const anchor of anchors){
    if(!anchor.el?.isConnected||identify(anchor.el)?.key!==anchor.key)
     anchor.el=[...bars].find(([e,b])=>e.isConnected&&b.dataset.tk===anchor.key)?.[0];
    if(!anchor.el)continue;
    const rect=anchor.el.getBoundingClientRect();
    if(!rect.height)continue;
    const box=scrollBox(anchor.el);
    const delta=rect.top-(box===document.scrollingElement?0:box.getBoundingClientRect().top)-anchor.y;
    if(Math.abs(delta)>1)box.scrollTo({top:box.scrollTop+delta,behavior:'instant'});
    break
   }
   frame=requestAnimationFrame(hold)
  }
  hold();
  return ()=>{if(!stopped){scan();cancelAnimationFrame(frame);expiry=performance.now()+3500;hold()}}
 }
 async function verifyItems(m,id,entries,retained){
  const expected=new Map();
  for(const turnId of new Set(entries.map(e=>e.turn))){
   const remaining=new Set(),visible=new Set(),seen=new Set();let cursor=null;
   do{
    if(seen.has(cursor))fail('消息分页重复');seen.add(cursor);
    const page=await m.sendRequest('thread/items/list',{threadId:id,turnId,limit:100,cursor});
    for(const row of page.data){
     if(row.turnId!==turnId||!row.item?.id)fail('消息标识不匹配');
     if(remaining.has(row.item.id))fail('消息分页重复');
     remaining.add(row.item.id);
     if(['userMessage','agentMessage'].includes(row.item.type))visible.add(row.item.id)
    }
    cursor=page.nextCursor
   }while(cursor);
   if(!remaining.size||entries.some(e=>e.turn===turnId&&remaining.has(e.item)))fail('请核对删除结果');
   const keep=retained[turnId];
   if(!keep?.length||keep.length!==visible.size||keep.some(key=>!visible.has(key)))fail('保留消息与预览不一致');
   expected.set(turnId,{keep,deleted:new Set(entries.filter(e=>e.turn===turnId).map(e=>e.item))})
  }
  return expected
 }
 async function reconcile(m,id,expected,empty,entries){
  const removed=new Set(entries.map(e=>JSON.stringify([e.turn,e.item])));
  function displayed(){
   for(const el of document.querySelectorAll('[data-completed-response-item][data-response-update-thread]')){
    const d=el.dataset;
    if(d.responseUpdateThread!==id||!el.getClientRects().length||el.closest('[hidden],[inert],[aria-hidden="true"]'))continue;
    if(removed.has(JSON.stringify([d.responseUpdateTurn,d.completedResponseItem])))return true
   }
   return false
  }
  async function stale(){
   let history;
   try{history=await m.getLoadedConversationHistory(id)}catch{}
   if(displayed())return [[null]];
   if(empty.length&&(!history?.turns||history.turns.some(t=>empty.includes(t.turnId))))return [[null]];
   return [...expected].filter(([turn,want])=>{
    const list=history?.turns?.find(t=>t.turnId===turn)?.items;
    if(!Array.isArray(list))return true;
    const ids=new Set(list.map(it=>it.id??it.itemId??it.item?.id));
    return want.keep.some(key=>!ids.has(key))||[...want.deleted].some(key=>ids.has(key))
   })
  }
  async function settled(){
   let left=await stale();
   // A late cache notification can restore the pre-archive view. Require two clean reads.
   let clean=!left.length;
   for(const delay of [60,120,180,300]){
    await new Promise(resolve=>setTimeout(resolve,delay));
    left=await stale();
    if(!left.length&&clean)return left;
    clean=!left.length
   }
   return left
  }
  let old=await settled();
  if(!old.length)return;
  try{
   for(const [turnId] of old)if(turnId)await m.loadOlderConversationTurnsPage(id,{turnId});
   if(!(await settled()).length)return
  }catch{}
  try{
   await m.hydrateBackgroundThreads([id],{includeTurns:true,refreshExisting:true});
   if(!(await settled()).length)return
  }catch{}
  const c=await m.getConversation(id);
  if(!c||c.threadRuntimeStatus?.type!=='idle'||c.unconfirmedTurnSubmissions?.some(t=>!t.terminal))fail('请重开聊天更新显示');
  await m.discardConversationFromCache(id);
  await m.hydrateBackgroundThreads([id],{includeTurns:true,refreshExisting:true});
  if((await settled()).length)fail('本地记录已更新，显示未核实')
 }
 function progress(targets){
  const keys=new Set(targets.map(t=>t.key)),changed=[];
  for(const b of bars.values())if(keys.has(b.dataset.tk)){
   const button=b.children[1];if(!button)continue;
   changed.push([button,button.textContent]);button.textContent=L('删除中…');b.setAttribute('aria-busy','true')
  }
  return ()=>{for(const [btn,label] of changed){btn.textContent=label;btn.parentElement?.removeAttribute('aria-busy')}}
 }

 function liveFiber(f){
  if(!f)return null;
  let root=f;
  while(root.return)root=root.return;
  if(root.tag!==3)return null;
  return root.stateNode.current===root?f:f.alternate
 }
 function watchChat(el,id){
  let f=el[Object.keys(el).find(k=>k.startsWith('__reactFiber$'))],provider,nav,route;
  for(let depth=0;f&&depth<200;depth++,f=f.return){
   const p=liveFiber(f)?.memoizedProps,v=p?.value;
   const loc=v?.location??p?.location;
   if(!provider&&loc&&['/local/'+id,'/c/'+id].includes(loc.pathname)){
    provider=f;route={pathname:loc.pathname,search:loc.search||'',hash:loc.hash||''}
   }
   const n=v?.navigator??p?.navigator;
   if(provider&&typeof n?.replace==='function'&&typeof n?.push==='function'){nav=n;break}
  }
  // Codex sidebar rows use local:<threadId>. They can be unmounted during archive.
  const attr='data-app-action-sidebar-thread-',key='local:'+id;
  const read=(r,k)=>r.getAttribute(attr+k);
  const active=r=>read(r,'active')==='true'||['page','true'].includes(r.getAttribute('aria-current'));
  const list=()=>[...document.querySelectorAll('['+attr+'id]')].filter(r=>!r.closest('[inert],[aria-hidden="true"],[data-sidebar-thread-drag-overlay]'));
  const matches=r=>[id,key].includes(read(r,'id'))&&(!read(r,'kind')||read(r,'kind')==='local')&&(!read(r,'host-id')||read(r,'host-id')==='local');
  const initial=list().filter(active);
  if(initial.length&&!initial.some(matches))return ()=>{};
  const startedHere=initial.some(matches)||el.isConnected&&identify(el)?.id===id;
  let closed=false,timer,until,clicked=false,routed=false,missingSince;
  const events=['pointerdown','keydown','wheel','touchstart','beforeinput','blur','pagehide'];
  function stop(){
   closed=true;clearTimeout(timer);
   for(const event of events)window.removeEventListener(event,stop,event!=='blur')
  }
  for(const event of events)window.addEventListener(event,stop,event!=='blur');
  function check(){
   const now=performance.now();
   if(closed||now>until||document.hidden)return stop();
   try{
    const p=liveFiber(provider)?.memoizedProps;
    const path=(p?.value?.location??p?.location)?.pathname;
    const home=['/','/new','/home'].includes(path);
    const rows=list();
    if(rows.some(r=>active(r)&&!matches(r)))return stop();
    const original=rows.filter(matches);
    const visible=[...document.querySelectorAll('[data-response-update-thread]')].filter(r=>r.getClientRects().length);
    const present=visible.some(r=>r.dataset.responseUpdateThread===id);
    if(!present&&visible.length)return stop();
    const selected=original.some(active);
    if(!home&&path&&path!==route?.pathname)return stop();
    if(!home&&(present||selected)){
     missingSince=undefined;
     if(clicked||routed)return stop()
    }else{
     missingSince??=now;
     const row=original.find(r=>r.getClientRects().length&&r.getAttribute('aria-disabled')!=='true'&&r.getAttribute('data-sidebar-thread-actions-disabled')!=='true'&&!r.matches(':disabled,[role="group"]'));
     if(startedHere&&row&&!selected&&!clicked&&now-missingSince>=32){
      clicked=true;
      row.click()
     }else if(home&&nav&&!routed&&(!row||clicked&&now-missingSince>450)){
      routed=true;Promise.resolve(nav.replace(route,null)).catch(()=>{})
     }
    }
   }catch{return stop()}
   timer=setTimeout(check,until-now>4800?24:100)
  }
  return ok=>{if(!ok||closed)return stop();until=performance.now()+6000;check()}
 }
 async function reopenAfterWrite(id){
  // The archived view is gone. Open the chat again from the home list so it
  // mounts from the committed records instead of the pre-write React tree.
  const key='local:'+id,attr='data-app-action-sidebar-thread-',wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
  for(const delay of [120,180,300,500,800,1200]){
   await wait(delay);
   try{
    const rows=[...document.querySelectorAll('['+attr+'id]')].filter(r=>!r.closest('[inert],[aria-hidden="true"],[data-sidebar-thread-drag-overlay]')&&r.getClientRects().length>0);
    const row=rows.find(r=>[id,key].includes(r.getAttribute(attr+'id'))&&(!r.getAttribute(attr+'kind')||r.getAttribute(attr+'kind')==='local'));
    if(row){row.click();await wait(450);return true}
   }catch{}
  }
  return false
 }
 async function single(m,x,ids,check,batch,el){
  const id=x.id;
  const base=batch?[...picked.values()]:[x];
  const request={id,ids,targets:base.map(({turn,user,item,visible,refs})=>item?{turn,user,item,...(refs?.length?{refs}:{})}:{turn,user,visible})};
  let entries,token,keep,empty,others;
  let retained,snapshot;
  {
   ({token,entries,empty=[],others=[],retained,snapshot}=await ask('preview',request));
   keep=ids.filter(t=>!empty.includes(t));
   const notice=entries.some(e=>e.phase==='question')?(index===0?'删除提问和选项。未选中的回答会保留，其中可能引用问题原文。':'Unselected answers remain and may quote the question. '):'';
   const note=empty.length?(index===0?(keep.length?'将移除选空的整轮及其工具记录。':'将清空所有轮次，保留会话和备份。'):(keep.length?'Empty turns and their tool history will be removed. ':'All turns will be cleared. The conversation and backup remain. ')):'';
   const progressOnly=entries.every(e=>e.phase==='commentary')&&others.length>0&&
    others.every(e=>e.phase==='commentary')&&Object.values(retained||{}).flat().length===others.length;
   const choices={others,extra:[],progressOnly};
   if(!await confirmHere(L('删除 ')+entries.length+(index===0?' 条消息？':'?'),entries.map(previewLine),notice+note+L('附图随消息移除，原图文件和本地备份保留。将临时归档再恢复一次，其他回复中的引用仍会保留。'),choices))return;
   if(choices.extra.length){
    // Recompute empty turns without asking twice or accepting a changed selection.
    const approved=[...entries,...choices.extra];
    request.targets.push(...choices.extra.map(({turn,item,role})=>({turn,item,user:role==='user'})));
    const final=await ask('preview',request);
    if(!snapshot||final.snapshot!==snapshot||final.entries.length!==approved.length||
       final.entries.some((e,k)=>['turn','item','role','text'].some(field=>e[field]!==approved[k][field])))fail('消息已变化，未删除');
    ({token,entries,empty,others,retained}=final);
    keep=ids.filter(t=>!empty.includes(t))
   }
  }
  await check();
  if(JSON.stringify(await list(m,id))!==JSON.stringify(ids))fail('会话已变化');
  const restoreView=remember(id,entries),finishProgress=progress(batch?[...picked.values()]:[x]);
  let archived=false,edited=false,restored=false,resumed=false,guarded=false,stage='准备';
   const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
   async function move(method,want){
    for(const delay of [0,80,180,350]){
     if(delay)await pause(delay);
     try{await m.sendRequest(method,{threadId:id});return}
     catch(err){
      // Unarchive can complete even when the client's response is lost.
      if(!want){
       try{if((await ask('location',request,token)).archived===false)return}catch{}
      }
      if(!/os error 32\b|winerror 32\b|sharing violation|另一个程序正在使用|另一进程正在使用/i.test(String(err)))throw err;
      const state=await ask('location',request,token);
      if(state.archived===want)return;
      if(delay===350)fail('Windows 文件共享冲突（32）')
     }
    }
   }
  try{
   await ask('guard',request,token);guarded=true;
   stage='临时归档';await move('thread/archive',true);archived=true;
   stage='等待卸载';
   for(const delay of [0,40,80,160,320,500,700]){
    if(delay)await pause(delay);
    const current=await m.sendRequest('thread/read',{threadId:id,includeTurns:false});
    if(current.thread?.id!==id)fail('会话编号不符');
    const state=current.thread.status?.type;
    if(state==='active')fail('会话正在运行，未删除');
    if(state==='notLoaded'){
     const active=await m.sendRequest('thread/loaded/list',{});
     if(!Array.isArray(active.data)||active.nextCursor)fail('无法核对已加载列表');
     if(!active.data.includes(id))break
    }
    if(delay===700)fail('客户端仍加载此会话，未删除')
   }
   stage='写入前核对';
   // Keep the thread archived until the locked replacement has committed.
   await ask('writeArchived',request,token);edited=true;picked.clear();renderTray();
   stage='恢复会话';await move('thread/unarchive',false);archived=false;restored=true;
   await ask('restored',request,token);guarded=false;
   stage='重新加载';
   await m.sendRequest('thread/resume',{threadId:id,excludeTurns:true});
   resumed=true;
   // Read-only verification retries only. Never replay writeArchived.
   let expected;
   for(const delay of [0,100,250,500]){
    if(delay)await pause(delay);
    try{
     if(JSON.stringify(await list(m,id))!==JSON.stringify(keep))fail('请重新打开会话核对轮次');
     expected=await verifyItems(m,id,entries.filter(e=>!empty.includes(e.turn)),retained);
     break
    }catch(err){if(delay===500)throw err}
   }
   await reconcile(m,id,expected,empty,entries);
   const count=others.length;
   if(index===0){
    const summary='已删除 '+entries.length+' 条。'+(count?'另有 '+count+' 条相关消息保留。':'');
    show(summary+'正在打开更新后的聊天…');
    const reopened=await reopenAfterWrite(id);
    show(summary+(reopened?'已重新打开更新后的聊天，请核对更新后的内容；不要重复删除。':'请点击左侧这个聊天，核对更新后的内容；不要重复删除。'));
   }else{
    show('Deleted '+entries.length+'.'+(count?' Other messages kept: '+count+'.':'')+' Reopening this chat to check the updated content; do not delete again.');
    await reopenAfterWrite(id);
   }
  }catch(e){
   // A lost archive reply can still mean the file moved. Check the actual state.
   if(guarded&&!archived&&!restored){
    try{archived=(await ask('location',request,token)).archived}catch{}
   }
   if(archived)try{await move('thread/unarchive',false);restored=true}
   catch{fail((edited?'已写入，请勿重复删除。':'')+'请在已归档的聊天里恢复该会话')}
   if(guarded)try{await ask('restored',request,token)}catch{}
   if(restored&&!resumed)try{await m.sendRequest('thread/resume',{threadId:id,excludeTurns:true})}catch{}
   if(edited)fail('已写入本地，请重启 Codex 核对，不要重复删除。');fail('【'+stage+'】'+e.message)
   }finally{finishProgress();restoreView()}
 }

 const style=document.createElement('style');
 style.textContent='.tk-bar{display:flex;gap:3px;width:max-content;max-width:100%;flex-wrap:wrap;align-items:center;margin:6px 0 12px;padding:2px;border:1px solid color-mix(in srgb,currentColor 17%,transparent);border-radius:13px;background:color-mix(in srgb,Canvas 92%,transparent);color:CanvasText;font:12px system-ui;position:relative;z-index:2}.tk-bar button{padding:4px 9px;cursor:pointer;border-radius:10px;color:inherit}.tk-bar button:hover{background:#7894ac33}.tk-msg{pointer-events:none;position:fixed;bottom:150px;left:50%;transform:translateX(-50%);background:#203042;color:white;padding:12px 18px;max-width:480px;border-radius:14px;z-index:2147483647;font:14px system-ui;box-shadow:0 4px 18px #0002}';
 style.textContent+='.tk-bar button[aria-pressed=true]{background:#087967;color:white}.tk-tray{position:fixed;bottom:80px;left:50%;transform:translateX(-50%);z-index:2147483600;box-shadow:0 4px 22px #0003;padding:6px;background:Canvas}.tk-dialog{margin:auto;border:1px solid #8885;border-radius:18px;padding:20px;width:min(430px,90vw);color:CanvasText;background:Canvas;box-shadow:0 12px 45px #0003;font:14px/1.55 system-ui}.tk-dialog::backdrop{background:#0002}.tk-dialog strong{font-size:17px}.tk-dialog section{overflow:auto;max-height:42vh;margin:12px 0}.tk-dialog p{white-space:pre-wrap;overflow-wrap:anywhere;padding:9px;background:#8881;border-radius:10px;margin:4px 0}.tk-dialog small{opacity:.76}.tk-dialog footer{display:flex;justify-content:flex-end;gap:10px;margin-top:16px}.tk-dialog button{padding:6px 14px;cursor:pointer;border-radius:9px;background:#8882}.tk-dialog button:last-child{background:#bf3434;color:white}';
 style.textContent+='.tk-dialog .tk-more-info{margin-top:10px;padding:8px 10px;border-left:3px solid #15957c;background:#15957c17}.tk-dialog summary{cursor:pointer;padding:10px 0;font-weight:600}.tk-dialog label{display:flex;gap:10px;white-space:pre-wrap;overflow-wrap:anywhere;align-items:flex-start;padding:9px 6px;cursor:pointer;border-top:1px solid #8883}.tk-dialog label:has(:checked){background:#15957c24}.tk-dialog input[type=checkbox]{appearance:auto;flex:none;margin-top:4px;accent-color:#11816e;width:16px;height:16px}';
 document.head.append(style);
 function show(text){
  if(index!==0&&/[一-龥]/.test(text)){
   if(text.startsWith('已写入'))text='Saved locally. Restart Codex to refresh this chat. Do not delete again.';
   else if(text.startsWith('已移除 '))text='History trimmed. Reopen the chat if needed.';
   else if(/窗口|本地聊天/.test(text))text='Open an idle local Codex chat in this window.';
   else if(/数据库|索引/.test(text))text='Incompatible or busy history database. Check Codex version.';
   else if(/已归档/.test(text))text='Restore this chat from Archived chats.';
   else text='Check chat history before retrying. The session may be busy or unsupported.';
  }
document.querySelector('.tk-msg')?.remove();const d=document.createElement('div');d.className='tk-msg';d.textContent=text;d.setAttribute('role','status');document.body.append(d);setTimeout(()=>d.remove(),5200)}
 const valid=x=>typeof x==='string'&&/^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/i.test(x);
 function identify(el){
  const d=el.dataset;
  let id=d.responseUpdateThread,turn=d.responseUpdateTurn,item=d.responseUpdateItem||d.historyMessageId,refs;
  if(d.responseUpdateHost&&d.responseUpdateHost!=='local')return;
  let user=el.hasAttribute('data-local-conversation-user-anchor') || !!el.closest('[data-local-conversation-user-anchor]');
  let fiber=el[Object.keys(el).find(k=>k.startsWith('__reactFiber$'))];
  const child=[fiber?.memoizedProps?.children?.props,fiber?.child?.memoizedProps].find(p=>p?.item?.type==="user-message");
  if(child?.item?.type==='user-message'){
   user=true;id=child.conversationId||child.threadId;turn=valid(child.turnId)?child.turnId:child.responseUpdateTurnId;
   const keys=[child.item.steeringItemId,child.item.searchItemId,item,child.item.id,d.historyMessageId];
   item=keys.find(v=>typeof v==='string'&&v);
   refs=[...new Set(keys.filter(v=>typeof v==='string'&&v&&v!==item))];
   if(child.hostId&&child.hostId!=='local')return
  }
  for(let n=0;fiber&&n<80;n++,fiber=fiber.return){
   const p=fiber.memoizedProps;if(!p)continue;
   const a=p.threadId||p.conversationId,b=p.turnId||p.turn?.turnId;
   if(valid(a)){if(id&&id!==a)return;id=a}
   if(valid(b)){if(turn&&turn!==b)return;turn=b}
   if(p.hostId&&p.hostId!=='local')return;
   if(valid(id)&&valid(turn))break;
  }
  if(valid(id)&&valid(turn)){
   if(!user){
    const refs=[item,d.completedResponseItem,d.historyMessageId,el.closest('[data-history-message-id]')?.dataset.historyMessageId];
    if(!item)item=refs.find(k=>typeof k==='string'&&/^msg_[a-zA-Z0-9_-]+$/.test(k));
    const keys=[...new Set(refs.filter(v=>typeof v==='string'&&v.startsWith('["request_user_input_async",')))];
    if(keys.length>1)return;
    if(keys.length===1){
     let parts;try{parts=JSON.parse(keys[0])}catch{return}
     if(item&&item!==keys[0]&&item!==parts[1])return;
     item=keys[0]
    }
   }
   const visible=item?undefined:(el.textContent||'').trim().slice(0,16000);
   return {id,turn,user,item,visible,refs,key:JSON.stringify([id,turn,user,item,...(item?[]:[visible])])}
  }
 }
 const fail=t=>{throw Error(t)};
 async function list(m,id){
  let rows=[],cursor=null,seen=new Set();
  do{
   if(seen.has(cursor))fail('分页异常，已取消');seen.add(cursor);
   const page=await m.sendRequest('thread/turns/list',{threadId:id,cursor,sortDirection:'asc',itemsView:'notLoaded',limit:100});
   rows.push(...page.data);cursor=page.nextCursor;
  }while(cursor);
  if(rows.some(t=>!valid(t.id)||t.status==='inProgress')||new Set(rows.map(t=>t.id)).size!==rows.length)fail('请等当前回复结束后再操作');
  return rows.map(t=>t.id)
 }
 let busy=false;
 async function cut(el,x,after){
  if(busy)return;
  busy=true;let link,lease,coord,done=false;
  try{
   const id=x.id;
   link=await host.appServerManagers.open('local');
   const m=link.manager;
   if(link.status!=='ready'||await m.getHostId()!=='local')fail('本地服务尚未就绪');
   async function check(){
    if(!localIds.has(id))fail('未核实本地会话');
    const c=await m.getConversation(id);
    if(c?.id!==id||c.ephemeral||c.threadAccess==='shared'||c.resumeState!=='resumed'||c.threadRuntimeStatus?.type!=='idle'||c.unconfirmedTurnSubmissions?.some(t=>!t.terminal)||!await m.hasLocalHistorySubscription(id))fail('仅支持当前窗口已加载且空闲的本地聊天');
    if(!el.isConnected||identify(el)?.key!==x.key)fail('此消息已变化，请重试');
   }
   await check();
   const ids=await list(m,id),pos=ids.indexOf(x.turn);
   if(pos<0)fail('无法定位这一轮');
   if(after==='single'||after==='batch'){
    coord=await m.getTurnCoordinator();lease=await coord.deferAutomaticTurns(id);
    return await single(m,x,ids,check,after==='batch',el)
   }
   const k=pos+Number(after);
   if(k===ids.length)return show('这一轮后面没有消息');
   if(!await confirmHere(L('确认截断历史'),[(after?L('保留这一整轮，删除之后的'):L('从这一轮开始删除，共'))+(ids.length-k)+(index===0?' 轮对话？':'?')],L('不会撤销文件改动，无法通过此按钮恢复。')))return;
   coord=await m.getTurnCoordinator();lease=await coord.deferAutomaticTurns(id);
   await check();
   if(JSON.stringify(ids)!==JSON.stringify(await list(m,id)))fail('聊天已发生变化，操作取消');
   const r=await m.sendRequest('thread/revert',{threadId:id,beforeTurnId:ids[k]});
   done=true;
   if(r?.thread?.id!==id||JSON.stringify(await list(m,id))!==JSON.stringify(ids.slice(0,k)))fail('请重新打开聊天核对结果');
   const stale=async()=>{const h=await m.getLoadedConversationHistory(id);return !h?.turns||h.turns.some(t=>ids.slice(k).includes(t.turnId))||(k>0&&!h.turns.some(t=>t.turnId===ids[k-1]))};
   if(await stale()){
    try{await m.hydrateBackgroundThreads([id],{includeTurns:true,refreshExisting:true})}catch{}
   }
   if(await stale()){
    const c=await m.getConversation(id);
    if(c?.threadRuntimeStatus?.type!=='idle'||c.unconfirmedTurnSubmissions?.some(t=>!t.terminal)||!await m.hasLocalHistorySubscription(id))fail('请重新打开此聊天');
    await m.discardConversationFromCache(id);
    await m.hydrateBackgroundThreads([id],{includeTurns:true,refreshExisting:true});
   }
   show('已移除 '+(ids.length-k)+' 轮'+(await stale()?'，请重新打开此聊天更新显示':''));
  }catch(e){show((done?'已提交，请勿重复操作。':'')+String(e.message).slice(0,125))}
  finally{for(const h of [lease,coord,link?.manager,link])try{h?.[Symbol.dispose]?.()}catch{}busy=false}
 }
 const bars=new Map();
 const shown=el=>el.isConnected&&el.getClientRects().length>0&&!el.closest('[hidden],[inert],[aria-hidden="true"]');
 function scan(){
  candidates.clear();
  for(const [el,b] of bars)if(!shown(el)||!b.isConnected||identify(el)?.key!==b.dataset.tk){b.remove();bars.delete(el)}
  const targets=new Set(document.querySelectorAll('[data-history-message-id],[data-response-update-turn],[data-local-conversation-user-anchor],[data-final-response],[data-completed-response-item]'));
  for(const btn of document.querySelectorAll('button[aria-haspopup="menu"]')){
   if(btn.closest('[data-response-update-turn],[data-completed-response-item],[data-final-response],.tk-bar'))continue;
   let f=btn[Object.keys(btn).find(k=>k.startsWith('__reactFiber$'))];
   for(let n=0;f&&n<34;n++,f=f.return){
    const p=f.memoizedProps;
    if(typeof p?.onFork==='function'&&valid(p.threadId||p.conversationId)&&valid(p.turnId)){
     const row=btn.parentElement;
     if(row&&!row.querySelector('[data-response-update-turn],[data-final-response]')&&![...targets].some(el=>identify(el)?.turn===p.turnId&&!identify(el)?.user))targets.add(row);
     break
    }
   }
  }
  for(const el of targets){
   if(!shown(el))continue;
   if(bars.has(el)){const current=identify(el);if(current)candidates.add(current.id);continue}
   if(el.closest('.tk-bar')||el.parentElement?.closest('[data-response-update-turn],[data-local-conversation-user-anchor],[data-completed-response-item]'))continue;
   const x=identify(el);if(!x)continue;
   if(!x.item&&!x.visible)continue;
   candidates.add(x.id);if(!localIds.has(x.id))continue;
   if(el.matches('[data-history-message-id]')&&!x.user&&!el.matches('[data-response-update-turn],[data-completed-response-item],[data-final-response]'))continue;
   if([...bars].some(([other,bar])=>other!==el&&bar.isConnected&&bar.dataset.tk===x.key&&shown(other)))continue;
   const b=document.createElement('div');b.className='tk-bar';b.dataset.tk=x.key;b.contentEditable='false';b.setAttribute('data-thread-find-skip','');
   if(x.user)b.style.marginLeft='auto';
   function button(name,title,fn){
    const btn=document.createElement('button');btn.type='button';btn.textContent=name;btn.title=title;
    btn.onclick=e=>{
     e.stopPropagation();e.preventDefault();if(!e.isTrusted||busy)return;
     // The desktop can reuse a progress row without replacing its DOM node.
     // Resolve the displayed item at click time, never the one from the previous render.
     const live=identify(el);
     if(!shown(el)||!live||live.id!==x.id||live.turn!==x.turn||live.user!==x.user||!localIds.has(live.id)){
      scan();return show('消息位置已变化，未执行操作')
     }
     if(live.key!==b.dataset.tk)scan();
     fn(live)
    };b.append(btn);return btn
   }
   button(L('↶ 撤回本轮'),L('删除本轮及后续所有轮次'),live=>cut(el,live,false));
   button(L('删除单条'),L('删除一条本地消息（含附图），保留后续轮次'),live=>cut(el,live,'single'));
   button(L('✂ 删此后'),L('保留本轮，删除后续整轮'),live=>cut(el,live,true));
   const multi=button(L('多选'),L('选择若干条，统一删除'),live=>select(live));
   if(picked.has(x.key)){multi.textContent=L('✓ 已选');multi.setAttribute('aria-pressed','true')}
   el.after(b);bars.set(el,b)
  }
 }
 let timer;
 const observer=new MutationObserver(()=>{if(!timer)timer=setTimeout(()=>{timer=null;scan()},180)});observer.observe(document.body,{subtree:true,childList:true,attributes:true,attributeFilter:['data-history-message-id','data-local-conversation-user-anchor','data-response-update-turn','data-response-update-thread','data-response-update-item','data-completed-response-item']});
  scan();show(L('TurnKit 0.6.9 Batch RC6 已加载 · 仅支持本地会话'));return 'installed'
})()
