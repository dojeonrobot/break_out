/* 쇼츠 만들기. 편집 정보만 바꾸므로 장면을 잘라도 원본은 유지한다. */
let shortBusy=null, shortRecorder=null;
const activeUpload=()=>shortBusy && shortBusy.form===S.form && shortBusy.key===S.writingKey;
function editOf(f) { return f.shortEdit ||= {clips:[],bgm:'',voice:1,volume:.22,musicName:''}; }
const clipSeconds=c=>c.end-c.start;
const usedSeconds=edit=>edit.clips.reduce((n,c)=>n+clipSeconds(c),0);
function rememberRemoval(form, kind, index, item) {
  const removed = (form.removedScenes ||= {});
  const stack = (removed[kind] ||= []);
  stack.push({index, item});
  if (stack.length > 24) stack.shift();
}
function undoRemoval(kind) {
  const f = S.form, stack = f.removedScenes?.[kind];
  if (!stack?.length) return;
  const {index, item} = stack[stack.length - 1];
  const pages = kind === 'page', list = pages ? f.storyPages : editOf(f).clips;
  if (list.length >= 24) return toast('먼저 장면 수를 23개 이하로 줄여 주세요.');
  if (pages && storyBody([...list, item]).length > 1200) return toast('글을 줄이면 삭제한 장을 복원할 수 있어요.');
  if (!pages && usedSeconds(editOf(f)) + clipSeconds(item) > 60.01) return toast('영상 길이를 줄이면 삭제한 장면을 복원할 수 있어요.');
  const at = Math.min(index, list.length);
  list.splice(at, 0, item); stack.pop();
  if (pages) { f.storyIndex = at; updateStoryPage(); seekStoryPage(); $('#storyLine').focus(); }
  else { changeShort(true); $('#shortScenes [data-cut="' + at + '"] [data-cut-val="caption"]').focus(); }
}
function shortStatus(message){$('#shortStatus').textContent=message;}
function changeShort(rebuild=false) {
  S.changedWriting=true;saveWriting();
  if(rebuild){fillForm();renderWiz();return;}
  renderPreview();renderWiz();
}
function drawShortEditor() {
  const host=$('#shortEditor'), f=S.form;host.hidden=f.format==='news';
  if(host.hidden)return;
  const edit=editOf(f),list=$('#shortScenes');
  $('#undoClip').hidden = !f.removedScenes?.clip?.length;
  host.querySelector('h3').textContent=f.format==='story'?'영상으로 만들기':'영상 편집';
  const key=JSON.stringify(edit.clips);
  if(list.dataset.key!==key) {
    list.dataset.key=key;
    list.innerHTML=edit.clips.map((c,i)=>`<section class="cut-row" data-cut="${i}"><div class="cut-head"><strong>장면 ${i+1}</strong><span>${clipSeconds(c).toFixed(1)}초</span><button type="button" data-cut-act="up" aria-label="장면 ${i+1} 앞으로" ${!i?'disabled':''}>↑</button><button type="button" data-cut-act="down" aria-label="장면 ${i+1} 뒤로" ${i===edit.clips.length-1?'disabled':''}>↓</button><button type="button" data-cut-act="remove">삭제</button></div>
      <div class="cut-trim"><label>시작(초)<input type="number" step="0.1" min="0" max="${c.end}" value="${c.start}" data-cut-val="start"></label><label>끝(초)<input type="number" step="0.1" min="0.2" max="${c.duration}" value="${c.end}" data-cut-val="end"></label><button type="button" data-cut-act="preview">이 장면 보기</button><button type="button" data-cut-act="split">나누기</button></div>
      <label class="cut-caption">장면 자막<input maxlength="120" placeholder="이 장면에서 할 말을 써 보세요" data-cut-val="caption" value="${esc(c.caption||'')}"></label></section>`).join('');
  }
  $('#shortLength').textContent=`${usedSeconds(edit).toFixed(1)} / 60초`;
  $('#shortMusic').value=Object.hasOwn(SHORT_TRACKS,edit.bgm)||!edit.bgm?edit.bgm:'file';
  $('#shortOwnMusic').textContent=edit.musicName||'';
  $('#voiceGain').value=Math.round(edit.voice*100);$('#musicGain').value=Math.round(edit.volume*100);
  $('#voiceValue').textContent=$('#voiceGain').value+'%';$('#musicValue').textContent=$('#musicGain').value+'%';
  const busy=!!activeUpload();host.querySelectorAll('[data-add-media]').forEach(b=>b.disabled=busy);
  if(!busy && shortBusy?.form!==f)shortStatus('');
}
function shortPayload(f,key){
  const a=S.data?.assignment;
  if(S.form!==f || S.writingKey!==key || S.data.phase!=='make')throw Error('라운드가 바뀌어 업로드를 중단했어요.');
  return {team:S.team,classId:S.data.classId,assignment:a.assignmentId||a.topicId};
}
async function shortUpload(file,kind,f,key) {
  if(file.size>96*1024*1024)throw Error('파일 하나는 96MB까지 올릴 수 있어요.');
  const send=(name,b)=>api('/shorts/'+name,{...shortPayload(f,key),...b});
  const info=await send('start',{size:file.size,kind});
  for(let offset=0;offset<file.size;){
    const blob=file.slice(offset,offset+info.chunkSize);
    const encoded=await new Promise((ok,no)=>{const rdr=new FileReader();rdr.onload=()=>ok(rdr.result.split(',')[1]);rdr.onerror=no;rdr.readAsDataURL(blob);});
    const result=await send('chunk',{id:info.id,offset,data:encoded});
    offset=result.offset;shortStatus(`${file.name} · 업로드 ${Math.round(offset/file.size*100)}%`);
  }
  shortStatus('어느 기기에서나 재생되도록 변환 중…');
  let result=await send('finish',{id:info.id});
  while(!result.ready) {
    await new Promise(r=>setTimeout(r,850));
    result=await send('status',{id:info.id});
    if(!result.ready && !result.processing)result=await send('finish',{id:info.id});
  }
  shortPayload(f,key);
  return result;
}
async function addShortFiles(files,kind) {
  if(!files.length||activeUpload())return;
  const form=S.form,key=S.writingKey,edit=editOf(form);
  const job={form,key};shortBusy=job;drawShortEditor();renderWiz();let message='';
  try{
    for(const file of files) {
      if(kind==='video' && (edit.clips.length>=24 || usedSeconds(edit)>59.8))throw Error('다른 장면을 줄이면 영상을 더 넣을 수 있어요.');
      const m=await shortUpload(file,kind,form,key);
      if(kind==='audio'){edit.bgm=m.id;edit.musicName=file.name;}
      else{
        const end=Math.floor(Math.min(60-usedSeconds(edit),m.duration)*1000)/1000;
        edit.clips.push({id:m.id,start:0,end,duration:m.duration,caption:'',poster:m.poster||null,name:file.name});
        if(m.duration>end+.1)message=`원본에서 앞 ${end.toFixed(1)}초를 넣었어요. 시작과 끝을 바꿀 수 있어요.`;
      }
      S.mstep='detail';changeShort(true);
    }
  }catch(e){message=e.message||'업로드에 실패했어요. 다시 시도해 주세요.';}
  finally{if(shortBusy===job)shortBusy=null;if(S.form===form){drawShortEditor();renderWiz();shortStatus(message||'추가했어요.');}}
}
function recordClose(){
  const r=shortRecorder;if(!r)return;r.discard=true;
  if(r.recorder?.state==='recording')r.recorder.stop();
  r.stream?.getTracks().forEach(t=>t.stop());clearInterval(r.timer);shortRecorder=null;
  const d=$('#shortCam');d.querySelector('video').srcObject=null;if(d.open)d.close();
}
async function recordShort(){
  if(activeUpload()||shortRecorder)return;
  if(!navigator.mediaDevices?.getUserMedia||!window.MediaRecorder){$('#shortCaptureFile').click();return;}
  const r={form:S.form,key:S.writingKey,discard:false};shortRecorder=r;
  const dlg=$('#shortCam'),screen=dlg.querySelector('video'),btn=$('#shortRecordButton');
  dlg.showModal();btn.disabled=true;btn.textContent='녹화 시작';$('#shortCamState').textContent='카메라를 여는 중…';
  try{
    const stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'}},audio:true});
    if(shortRecorder!==r||r.form!==S.form){stream.getTracks().forEach(t=>t.stop());return;}
    r.stream=stream;screen.srcObject=stream;await screen.play();
    const track=stream.getVideoTracks()[0];
    if(!track || track.readyState!=='live')throw Error('camera unavailable');
    track.addEventListener('ended',()=>{if(shortRecorder===r){recordClose();shortStatus('카메라 연결이 끊겼어요. 다시 촬영하거나 영상 파일을 올려 주세요.');}},{once:true});
    btn.disabled=false;$('#shortCamState').textContent='카메라와 마이크 준비 완료';
    btn.onclick=()=>{
      if(r.recorder?.state==='recording'){r.recorder.stop();return;}
      const mime=['video/webm;codecs=vp8,opus','video/mp4;codecs=avc1.42E01E,mp4a.40.2','video/webm','video/mp4'].find(x=>MediaRecorder.isTypeSupported(x));
      try{r.recorder=new MediaRecorder(stream,{...(mime?{mimeType:mime}:{}),videoBitsPerSecond:2200000});}catch{recordClose();$('#shortCaptureFile').click();return;}
      const pieces=[];r.recorder.ondataavailable=e=>{if(e.data.size)pieces.push(e.data);};
      r.recorder.onstop=()=>{const keep=!r.discard && r.form===S.form && r.key===S.writingKey;const type=r.recorder.mimeType;
        if(shortRecorder===r)recordClose();if(keep&&pieces.length)addShortFiles([new File(pieces,'촬영 영상.'+(type.includes('mp4')?'mp4':'webm'),{type})],'video');};
      r.recorder.start(400);btn.textContent='녹화 끝내기';const start=Date.now();
      const tick=()=>{const secs=(Date.now()-start)/1000;$('#shortCamState').textContent='녹화 중 · '+shortTime(secs)+' / 1:00';if(secs>=60&&r.recorder?.state==='recording')r.recorder.stop();};
      tick();r.timer=setInterval(tick,250);
    };
  }catch{if(shortRecorder===r){recordClose();shortStatus('카메라·마이크 권한을 확인하거나 찍어 둔 영상을 올려 주세요.');}}
}
function storyBody(pages){return pages.map(s=>s.text).filter(t=>t.trim()).join('\n\n');}
function drawStoryWriter(show){
  const host=$('#storyWriter');host.hidden=!show;
  if(!show)return;
  const f=S.form;
  if(!f.storyPages?.length || storyBody(f.storyPages)!==f.body){
    const texts=paras(f.body),old=f.storyPages||[],images=[f.imageId,...(f.extraImages||[])];
    const count=Math.max(1,texts.length,old.length?0:images.length);
    f.storyPages=Array.from({length:count},(_,i)=>({text:texts[i]||'',imageId:old[i]?.imageId??images[Math.min(i,images.length-1)]??null}));
    f.body=storyBody(f.storyPages);
  }
  const pages=f.storyPages;
  $('#undoPage').hidden = !f.removedScenes?.page?.length;
  pages[0].imageId=f.imageId||null;
  const i=f.storyIndex=Math.max(0,Math.min(f.storyIndex||0,pages.length-1));
  const strip=$('#storyPages'),key=JSON.stringify([i,pages.map(s=>s.imageId)]);
  if(strip.dataset.key!==key){
    strip.dataset.key=key;
    strip.innerHTML=pages.map((s,j)=>`<button type="button" class="opt" data-story-page="${j}" aria-pressed="${i===j}">${s.imageId?'<img src="'+imgSrc(s.imageId)+'" alt="">':''}${j+1}장</button>`).join('');
  }
  $('#storyLineLabel').textContent=(i+1)+'장의 이야기';
  const line=$('#storyLine');
  if(line.value!==pages[i].text)line.value=pages[i].text;
  const otherLength=storyBody(pages.filter((_,j)=>j!==i)).length;
  line.maxLength=Math.max(pages[i].text.length,1200-otherLength-(otherLength?2:0));
  for(const [act,disabled] of Object.entries({add:pages.length>=24 || f.body.length>1198,left:i===0,right:i===pages.length-1,remove:pages.length===1,clear:!pages[i].imageId})){
    host.querySelector('[data-page-action="'+act+'"]').disabled=disabled;
  }
}
function seekStoryPage(){
  const reel=PL.reel;
  if (reel?.post.id === 'preview' && !S.form.shortEdit?.clips?.length) {
    reel.seek(reel.lengths.slice(0, S.form.storyIndex || 0).reduce((sum, length) => sum + length, 0));
  }
}
function updateStoryPage(){
  const f=S.form;
  f.body=storyBody(f.storyPages);f.imageId=f.storyPages[0].imageId;
  f.extraImages=f.storyPages.slice(1).map(s=>s.imageId).filter(Boolean);
  S.changedWriting=true;S.mstep='detail';fillForm();
}
function initShortEditor(){
  $('#storyPhotoFile').onchange=e=>{
    const file=e.target.files[0],page=S.form.storyPages?.[S.form.storyIndex];e.target.value='';
    if(file && page)uploadFile(file,'page',page);
  };
  $('#storyLine').oninput=e=>{
    const f=S.form;f.storyPages[f.storyIndex].text=e.target.value;f.body=storyBody(f.storyPages);
    S.changedWriting=true;S.mstep='detail';$('#formErr').textContent='';
    drawStoryWriter(true);renderPreview();
  };
  $('#storyWriter').onclick=e=>{
    const btn=e.target.closest('button');if(!btn)return;
    const f=S.form,pages=f.storyPages,i=f.storyIndex,act=btn.dataset.pageAction;
    if (btn.id === 'undoPage') return undoRemoval('page');
    if(btn.dataset.storyPage!==undefined){f.storyIndex=Number(btn.dataset.storyPage);S.mstep='detail';drawStoryWriter(true);renderPreview();seekStoryPage();return;}
    if(act==='upload'){$('#storyPhotoFile').click();return;}
    if(act==='photo'){const selected=pages[i];albumOpen(id=>{if(S.form!==f||!pages.includes(selected))return;selected.imageId=id;updateStoryPage();});return;}
    if(act==='clear')pages[i].imageId=null;
    if(act==='add'){pages.splice(i+1,0,{text:'',imageId:null});f.storyIndex=i+1;}
    if(act==='remove' && pages.length>1){rememberRemoval(f,'page',i,pages.splice(i,1)[0]);f.storyIndex=Math.min(i,pages.length-1);}
    if(act==='left'||act==='right'){
      const j=i+(act==='left'?-1:1);
      if(j<0 || j>=pages.length)return;
      [pages[i],pages[j]]=[pages[j],pages[i]];f.storyIndex=j;
    }
    updateStoryPage();seekStoryPage();
    if(act==='add')$('#storyLine').focus();
  };
  $('#shortEditor').addEventListener('click',e=>{
    const b=e.target.closest('button');if(!b)return;
    if (b.id === 'undoClip') return undoRemoval('clip');
    if(b.dataset.addMedia==='file')return $('#shortFile').click();
    if(b.dataset.addMedia==='camera')return recordShort();
    if(b.dataset.addMedia==='music')return $('#shortAudioFile').click();
    const act=b.dataset.cutAct;if(!act)return;const i=Number(b.closest('[data-cut]').dataset.cut);
    const edit=editOf(S.form), c=edit.clips[i],offset=edit.clips.slice(0,i).reduce((n,x)=>n+clipSeconds(x),0);
    if(act==='preview'){if(S.mstep!=='detail'){S.mstep='detail';renderPreview();}PL.reel?.seek(offset+.0001);PL.reel?.play();return;}
    if(act==='remove')rememberRemoval(S.form,'clip',i,edit.clips.splice(i,1)[0]);
    if(act==='up' && i>0)[edit.clips[i-1],edit.clips[i]]=[c,edit.clips[i-1]];
    if(act==='down' && i+1<edit.clips.length)[edit.clips[i],edit.clips[i+1]]=[edit.clips[i+1],c];
    if(act==='split'){
      if(edit.clips.length>=24||clipSeconds(c)<.4)return shortStatus('0.4초 이상인 장면을 골라 주세요. 최대 24장면까지 만들 수 있어요.');
      const playhead=(PL.reel?.time??-1)-offset;
      const delta=playhead>=.2 && playhead<=clipSeconds(c)-.2?playhead:clipSeconds(c)/2;
      const point=Math.round((c.start+delta)*1000)/1000;
      edit.clips.splice(i,1,{...c,end:point},{...c,start:point});
    }
    changeShort(true);
  });
  $('#shortEditor').addEventListener('change',e=>{
    const el=e.target, key=el.dataset.cutVal,edit=editOf(S.form);
    if(el=== $('#shortFile')||el===$('#shortAudioFile')||el===$('#shortCaptureFile')){
      const files=Array.from(el.files);el.value='';addShortFiles(files,el.id==='shortAudioFile'?'audio':'video');return;
    }
    if(el.id==='shortMusic'){
      if(el.value==='file'){drawShortEditor();$('#shortAudioFile').click();return;}
      edit.bgm=el.value;edit.musicName='';changeShort(true);return;
    }
    if(!key||key==='caption')return;
    const c=edit.clips[Number(el.closest('[data-cut]').dataset.cut)];
    const value=Number(el.value),len=key==='start'?c.end-value:value-c.start;
    if(!el.value||!Number.isFinite(value)||value<0||value>c.duration+.001||len<.15||usedSeconds(edit)-clipSeconds(c)+len>60.01){
      el.value=c[key];return shortStatus('끝은 시작보다 뒤여야 하고, 전체 길이는 60초 이내여야 해요.');
    }
    c[key]=value;changeShort(true);shortStatus('');
  });
  $('#shortEditor').addEventListener('input',e=>{
    const el=e.target,edit=editOf(S.form);
    if(el.dataset.cutVal==='caption'){
      edit.clips[Number(el.closest('[data-cut]').dataset.cut)].caption=el.value;
      $('#shortScenes').dataset.key=JSON.stringify(edit.clips);changeShort(false);
      const i=Number(el.closest('[data-cut]').dataset.cut);PL.reel?.seek(edit.clips.slice(0,i).reduce((s,c)=>s+clipSeconds(c),0));return;
    }
    if(el.id!=='voiceGain'&&el.id!=='musicGain')return;
    const voice=el.id==='voiceGain';edit[voice?'voice':'volume']=Number(el.value)/100;
    $(voice?'#voiceValue':'#musicValue').textContent=el.value+'%';S.changedWriting=true;saveWriting();
    if(PL.reel?.post.id==='preview'){PL.reel.edit=edit;PL.reel.volumes();}
  });
  $('#shortListen').onclick=()=>{
    const a=$('#shortAudition'),src=shortMusicSrc(editOf(S.form));
    if(!src)return shortStatus('먼저 배경음악을 골라 주세요.');
    if(!a.paused){a.pause();return;}
    if(a.getAttribute('src')!==src)a.src=src;a.volume=editOf(S.form).volume;
    PL.reel?.pause();a.play().catch(()=>shortStatus('음악을 재생하지 못했어요.'));
  };
  const audio=$('#shortAudition');audio.onplay=()=>$('#shortListen').textContent='미리 듣기 정지';
  audio.onpause=audio.onended=()=>$('#shortListen').textContent='미리 듣기';
  $('#shortMusic').addEventListener('change',()=>audio.pause());
  $('#shortCamClose').onclick=recordClose;$('#shortCam').addEventListener('cancel',recordClose);
  window.addEventListener('pagehide',recordClose);
}
