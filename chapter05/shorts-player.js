/* 쇼츠 재생. 사진으로 만든 기존 글과 직접 찍은 영상을 같은 시간축에서 재생한다. */
const SHORT_TRACKS = {bounce:'통통 튀는 팝',walk:'가벼운 산책',mystery:'무슨 일이지?'};
function shortMusicSrc(edit) {
  if (!edit?.bgm) return '';
  return Object.hasOwn(SHORT_TRACKS,edit.bgm) ? 'audio/shorts/'+edit.bgm+'.mp3' : API+'/shorts/media/'+edit.bgm+'.m4a';
}
const SHORT_EXAMPLES={"wait":8.755,"choco":9.421,"meerkat":10.555};
const STORY_EXAMPLES={"ticket":[3.2,9.188],"popup":[4.7,9.655],"fog":[3.3,8.521],"ferry-late":[4.9,10.221]};
const exampleVideoQuery = new URL(document.currentScript.src).search;
function shortSceneLength(s) { return s.videoId || s.demo ? (s.end-s.start)*1000 : durOf('shorts',s.text); }
function shortTime(seconds) {
  const n=Math.max(0,Math.floor(seconds||0));
  return `${Math.floor(n/60)}:${String(n%60).padStart(2,'0')}`;
}
function shortCaptions(text) {
  const words=(text||'').trim().split(/\s+/u), parts=[]; let line='';
  for(const word of words) {
    if (line && line.length+word.length>19) {parts.push(line);line='';}
    line+=(line?' ':'')+word;
  }
  if(line) parts.push(line);
  return parts;
}
class ShortPlayer {
  constructor(root,post,autoplay) {
    this.root=root;this.post=post;this.edit=post.shortEdit||{};
    this.items=scenesOf(post);this.lengths=this.items.map(s=>(post.format==='story' && !s.videoId && !s.demo ? durOf('story',s.text) : shortSceneLength(s))/1000);
    this.total=this.lengths.reduce((n,s)=>n+s,0);
    this.time=0;this.index=-1;this.playing=false;this.muted=false;
    this.stage=root.querySelector('.sc-stage');
    this.storyBars=[...root.querySelectorAll('.story-bars b')];
    this.bgm=new Audio(); this.bgm.loop=true;this.bgm.preload='none';
    const music=shortMusicSrc(this.edit);if(music)this.bgm.src=music;
    this.transport=root.parentElement.querySelector('.short-transport');
    if(this.transport) {
      const scrub=this.transport.querySelector('input');scrub.max=this.total;
      scrub.oninput=()=>this.seek(Number(scrub.value));
      this.transport.querySelector('button').onclick=()=>this.toggle();
    }
    this.soundButton=root.querySelector('[data-short-sound]');
    this.soundButton.onclick=()=>{this.muted=!this.muted;this.volumes();if(!this.muted){if(!this.playing)this.play();else this.startMedia();}};
    this.seek(0);this.pause();
    if(autoplay)this.play();
  }
  volumes() {
    if(this.video){this.video.volume=this.edit.voice??1;this.video.muted=this.muted||this.edit.voice===0;}
    this.bgm.volume=this.edit.volume??.22;this.bgm.muted=this.muted;
    this.soundButton.textContent=this.muted?'소리 켜기':'소리 끄기';this.soundButton.setAttribute('aria-pressed',String(!this.muted));
    this.soundButton.hidden=!(this.video||this.bgm.getAttribute('src'));
  }
  draw(index) {
    this.video?.pause();
    const s=this.items[index],prior=this.items[this.index];
    const reuse=!!(this.video && s.demo && prior?.demo===s.demo);
    this.index=index;
    const poster=s.imageId ? imgSrc(s.imageId) : s.img ? imgSrc(s.img) : '';
    const scene=reuse ? this.video.parentElement : document.createElement('div');
    if(reuse){
      for(const overlay of [...this.stage.children])if(overlay!==scene)overlay.remove();
    } else {
      scene.className='sc-scene';this.stage.replaceChildren(scene);this.video=null;
    }
    if(s.videoId||s.demo) {
      const video=this.video||document.createElement('video');this.video=video;video.className='sc-img short-film';video.playsInline=true;video.preload='auto';
      if(poster)video.poster=poster;
      if(!reuse)video.src=s.demo?'video/'+(this.post.format==='story'?'stories/':'shorts/')+s.demo+'.mp4'+exampleVideoQuery:API+'/shorts/media/'+s.videoId+'.mp4';
      video.onerror=()=>{if(this.video!==video)return;this.pause();this.caption.textContent='영상을 불러오지 못했어요. 다시 재생해 주세요.';};
      video.onloadedmetadata=()=>{if(this.video!==video)return;video.currentTime=s.start+Math.max(0,this.time-this.offset);if(this.playing)this.startMedia();};
      if(!reuse)scene.append(video);
    } else if(poster) {
      const img=document.createElement('img');img.alt='';img.className='sc-img kb';img.src=poster;
      img.style.animationName=['kb1','kb2','kb3'][index%3];img.style.animationDuration=this.lengths[index]+'s';scene.append(img);
    } else {
      scene.classList.add('sc-plain');scene.style.background=this.post.author?.color||'#223946';
    }
    this.caption=document.createElement('div');this.caption.className='short-caption';this.stage.append(this.caption);
    if(s.sticker){this.stage.insertAdjacentHTML('beforeend',storyStickerHTML(s.sticker));icons();}
    if(this.post.format==='story'){
      this.root.querySelector('.story-time').textContent=s.time||this.post.postedAt||'';
      this.root.querySelector('.story-page-count').textContent=(index+1)+' / '+this.items.length;
      if(!index && this.post.tags){const tags=document.createElement('div');tags.className='story-tags';tags.textContent=this.post.tags;this.stage.append(tags);}
    }
    this.storyBars.forEach((bar,i)=>bar.style.width=i<index?'100%':'0%');
    this.phrases=this.post.format==='story' && !this.video && (s.text||'').length<=84 ? [s.text||''] : shortCaptions(s.text);this.lastPhrase=-1;
    this.root.querySelectorAll('.sc-dots i').forEach((d,i)=>d.classList.toggle('on',i===index));
    this.volumes();
  }
  seek(time) {
    const replay=this.root.querySelector('.story-replay');if(replay)replay.hidden=true;
    this.ended=false;this.time=Math.max(0,Math.min(this.total-.001,time));let start=0,idx=0;
    while(idx<this.items.length-1 && start+this.lengths[idx]<=this.time){start+=this.lengths[idx++];}
    this.offset=start;
    if(this.index!==idx)this.draw(idx);
    if(this.video?.readyState>=1)this.video.currentTime=this.items[idx].start+this.time-start;
    this.syncMusic();this.paint();this.lastTick=performance.now();
    if(this.playing)this.startMedia();
  }
  syncMusic() {
    if(Number.isFinite(this.bgm.duration))this.bgm.currentTime=this.time%this.bgm.duration;
  }
  startMedia() {
    if(!this.playing)return;
    const video=this.video;
    const start=el=>el.play().catch(e=>{
      if(e.name==='NotAllowedError' && this.playing && (el===this.video||el===this.bgm) && !this.muted){
        this.muted=true;this.volumes();el.play().catch(()=>{});
      }
    });
    if(video?.readyState>=1)start(video);
    if(this.bgm.getAttribute('src') && !this.muted)start(this.bgm);
  }
  paint() {
    const local=Math.max(0,this.time-this.offset),len=this.lengths[this.index];
    if(this.storyBars[this.index])this.storyBars[this.index].style.width=Math.min(100,local/len*100)+'%';
    const i=Math.min(this.phrases.length-1,Math.floor(local/len*this.phrases.length));
    if(i!==this.lastPhrase){this.caption.textContent=this.phrases[i]||'';this.lastPhrase=i;}
    const bar=this.root.querySelector('.sc-prog b');if(bar)bar.style.width=(100*this.time/this.total)+'%';
    if(this.transport){this.transport.querySelector('input').value=this.time;this.transport.querySelector('output').textContent=shortTime(this.time)+' / '+shortTime(this.total+.001);}
  }
  tick=(stamp)=>{
    if(!this.playing)return;
    if(this.video) {
      if(this.video.readyState>=2 && !this.video.seeking) {
        const at=this.video.currentTime-this.items[this.index].start;
        this.time=this.offset+Math.max(0,at);
        if(this.bgm.getAttribute('src')&&!this.muted){
          if(this.video.paused&&!this.video.ended)this.bgm.pause();
          else if(this.bgm.paused&& !this.video.paused)this.startMedia();
        }
      }
    } else this.time+=(stamp-this.lastTick)/1000;
    this.lastTick=stamp;
    if(this.time>=this.offset+this.lengths[this.index]-.025||this.video?.ended) {
      if(this.index===this.items.length-1 && this.post.format==='story'){this.endStory();return;}
      this.seek(this.index===this.items.length-1?0:this.offset+this.lengths[this.index]+.0001);
    } else this.paint();
    this.frame=requestAnimationFrame(this.tick);
  };
  endStory() {
    this.pause();this.ended=true;this.time=this.total;this.paint();
    this.root.querySelector('.story-replay').hidden=false;
    this.root.querySelector('.sc-tap').setAttribute('aria-label','다시 재생');
  }
  play() {
    if(this.playing)return;if(this.ended)this.seek(0);this.playing=true;this.root.classList.remove('paused');
    this.root.querySelector('.sc-tap').setAttribute('aria-label','일시정지');
    if(this.transport)this.transport.querySelector('button').textContent='일시정지';
    this.lastTick=performance.now();this.syncMusic();this.startMedia();this.frame=requestAnimationFrame(this.tick);
  }
  pause() {
    this.playing=false;cancelAnimationFrame(this.frame);this.video?.pause();this.bgm.pause();
    this.root.classList.add('paused');this.root.querySelector('.sc-tap').setAttribute('aria-label','재생');
    if(this.transport)this.transport.querySelector('button').textContent='재생';
  }
  toggle(){this.playing?this.pause():this.play();}
  step(n){if(n<0 && this.index===0 && this.post.format==='story' && S.modal===this.post.id){const prev=neighborPost(-1,'story');if(prev){openPost(prev.id);return;}}
    if(n>0&&this.index===this.items.length-1&&this.post.format==='story'){this.endStory();return;}
    const i=Math.max(0,Math.min(this.items.length-1,this.index+n));this.seek(this.lengths.slice(0,i).reduce((a,b)=>a+b,0));}
  stop(){this.pause();if(this.video){this.video.onloadedmetadata=null;this.video.onerror=null;this.video.removeAttribute('src');this.video.load();}this.bgm.removeAttribute('src');this.bgm.load();}
}
