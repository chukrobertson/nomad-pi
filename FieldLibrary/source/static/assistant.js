'use strict';
const $=id=>document.getElementById(id);
const speakerNames={sixx:'Sixx',patch:'Patch',bob:'Bob'};
let active=null, session='', shownJob=null;
async function api(path,data){const r=await fetch(path,{method:data?'POST':'GET',headers:data?{'Content-Type':'application/json'}:{},body:data?JSON.stringify(data):undefined});const j=await r.json();if(!r.ok)throw Error(j.error||'Request failed');return j;}
function show(job){
  $('status').textContent=job.error||`${job.status.replaceAll('_',' ')} · ${job.elapsed_seconds}s`;
  $('answer').textContent=job.text||'';
  if(job.citation_check?.unknown_citations?.length||job.citation_check?.missing_citations){$('status').textContent+=' · Check the sources: the answer has missing or invalid citations.';}
  $('activity').textContent=job.calls?.length?JSON.stringify(job.calls,null,2):'No tools used yet.';
  $('sources').replaceChildren();
  for(const s of job.sources||[]){const p=document.createElement('div'),a=document.createElement('a');p.className='citation';
    // Only library-generated, local page paths become links.
    if(typeof s.url==='string'&&/^\/(read|files)\//.test(s.url)&&!s.url.includes('\\')){a.href=s.url;a.textContent=`[${s.citation}] ${s.title}${s.page?' · PDF page '+s.page:''}`;p.append(a);const quote=document.createElement('blockquote');quote.textContent=s.excerpt||'';p.append(quote);$('sources').append(p);}}
}
function busy(value){
  for(const id of ['ask','stop','new-chat','conversation','voice','model'])$(id).disabled=value;
  $('delete-chat').disabled=value||!session;$('cancel').disabled=!value;
}
function sourcesInto(parent,sources){
  for(const s of sources||[]){
    if(typeof s.url!=='string'||!/^\/(read|files)\//.test(s.url)||s.url.includes('\\'))continue;
    const a=document.createElement('a');a.href=s.url;a.textContent=`[${s.citation}] ${s.title}${s.page?' · PDF page '+s.page:''}`;
    const p=document.createElement('p');p.append(a);parent.append(p);
  }
}
async function history(){
  $('history').replaceChildren();
  if(!session)return;
  const chat=await api('/api/assistant/conversation?id='+encodeURIComponent(session));
  for(const turn of chat.turns){
    if(turn.id===shownJob)continue;
    const article=document.createElement('article');article.className='chat-turn';
    const question=document.createElement('p');question.className='chat-question';question.textContent=turn.question;
    const name=document.createElement('strong');name.textContent=speakerNames[turn.voice]||'Assistant';
    const answer=document.createElement('p');answer.className='answer';answer.textContent=turn.status==='done'?turn.answer:(turn.error||turn.status);
    article.append(question,name,answer);sourcesInto(article,turn.sources);$('history').append(article);
  }
}
function notes(items){
  $('notes').replaceChildren();
  for(const item of items){
    const li=document.createElement('li'),text=document.createElement('span'),remove=document.createElement('button');
    text.textContent=item.text;remove.type='button';remove.className='quiet';remove.textContent='Forget';remove.setAttribute('aria-label','Forget note: '+item.text);
    remove.addEventListener('click',async()=>{try{notes((await api('/api/assistant/forget-note',{id:item.id})).notes);}catch(e){$('note-status').textContent=e.message;}});
    li.append(text,remove);$('notes').append(li);
  }
}
async function state(){
  const data=await api('/api/assistant/state');
  $('conversation').replaceChildren(new Option('New conversation',''));
  for(const chat of data.sessions)$('conversation').append(new Option(chat.title,chat.id));
  const available=data.available_models||[];
  for(const option of $('model').options)option.disabled=!available.includes(option.value);
  if($('model').selectedOptions[0]?.disabled){const first=[...$('model').options].find(option=>!option.disabled);if(first)$('model').value=first.value;}
  $('conversation').value=session;notes(data.notes);$('delete-chat').disabled=!!active||!session;
  return data;
}
async function watch(job){
  active=job.id;shownJob=job.id;session=job.session;localStorage.setItem('deck-session',session);
  busy(true);show(job);await state();await history();
  try{
    while(!['done','error','cancelled'].includes(job.status)){
      await new Promise(r=>setTimeout(r,1200));job=await api('/api/jobs/'+encodeURIComponent(active));show(job);
    }
  }finally{active=null;busy(false);await state();await history();}
}
$('ask-form').addEventListener('submit',async e=>{
  e.preventDefault();if(active)return;busy(true);$('status').textContent='Loading model…';$('answer').textContent='';$('sources').replaceChildren();
  try{await watch(await api('/api/assistant',{question:$('query').value,model:$('model').value,voice:$('voice').value,session:session||null}));}
  catch(err){$('status').textContent=err.message;active=null;busy(false);}
});
$('new-chat').addEventListener('click',async()=>{
  session='';shownJob=null;localStorage.removeItem('deck-session');$('query').value='';$('answer').textContent='';$('sources').replaceChildren();$('history').replaceChildren();$('activity').textContent='No tools used yet.';$('status').textContent='New conversation. Sixx and its extensions share its context.';await state();
});
$('conversation').addEventListener('change',async()=>{
  session=$('conversation').value;shownJob=null;localStorage.setItem('deck-session',session);$('answer').textContent='';$('sources').replaceChildren();$('delete-chat').disabled=!session;
  try{await history();$('status').textContent='Conversation loaded.';}catch(e){$('status').textContent=e.message;}
});
$('delete-chat').addEventListener('click',async()=>{
  if(!session||active)return;
  try{await api('/api/assistant/delete-conversation',{id:session});$('new-chat').click();}catch(e){$('status').textContent=e.message;}
});
$('note-form').addEventListener('submit',async e=>{
  e.preventDefault();try{notes((await api('/api/assistant/note',{text:$('note').value})).notes);$('note').value='';$('note-status').textContent='Saved for Sixx and its extensions.';}catch(err){$('note-status').textContent=err.message;}
});
$('cancel').addEventListener('click',async()=>{if(!active)return;try{await api('/api/cancel',{id:active});}catch(e){$('status').textContent=e.message;}});
$('stop').addEventListener('click',async()=>{try{await api('/api/stop',{});$('status').textContent='AI unloaded. Ready.';}catch(e){$('status').textContent=e.message;}});
for(const b of document.querySelectorAll('[data-query]'))b.addEventListener('click',()=>{$('query').value=b.dataset.query;$('query').focus();});
(async()=>{
  try{
    const data=await state();session=localStorage.getItem('deck-session')||data.sessions[0]?.id||'';
    if(!data.sessions.some(chat=>chat.id===session))session='';
    if(data.active?.session){$('voice').value=data.active.voice;await watch(data.active);}
    else{$('conversation').value=session;await history();busy(false);}
  }catch(e){$('status').textContent='Could not load saved conversations: '+e.message;}
})();
