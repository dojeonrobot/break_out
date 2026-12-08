/* 도로그램 추가 기능 (2026-11-30). feed.html 의 본문 스크립트 다음에 읽는다.
   1) 관리자 진행판(한 화면)과 설정  2) 배정 안내 줄  3) 도로랜드 사진첩  4) 빈칸 틀  5) 사진 편집 */

// ---------- 배정 안내: 꼭 넣을 사실 / 실제 기록 / 쓰는 요령 ----------
function asgLinesHTML(a) {
  const real = a.truth === 'real';
  const fact = (real ? a.keep : a.catch) || (a.brief || '').replace(/^(그대로 쓸 것|실제 기록):\s*/, '');
  return fact ? `<p class="msn-fact"><b>${real ? '꼭 넣을 사실' : '기록부의 실제 내용'}</b>${esc(fact)}</p>` : '';
}
/* 정답 해설에 들어가는 이유: 요령 문장은 빼고 앞의 둘만 */
function asgWhy(a) { return (a.truth === 'real' ? a.keep : a.catch) || a.brief || a.title || ''; }

// ---------- 관리자 진행판 ----------
const AB_SHORT = { read: '예제', make: '실습', judge: '판별', reveal: '결과' };
const truthChip = t => `<span class="ab-chip ${t === 'real' ? 'real' : 'fake'}">${C.MISSION[t]?.team || '배정 전'}</span>`;
const agoText = ms => { const m = Math.floor((Date.now() - ms) / 60000); return m < 1 ? '방금 올림' : `${m}분 전 올림`; };
const teamsText = ts => ts.map(t => t + '조').join('·');

function tmTick() {
  const d = S.data, timer = d?.timer;
  const remaining = timer ? Math.max(0, timer.left ?? (timer.end - Date.now() - (S.clockOffset || 0))) : 0;
  const seconds = Math.ceil(remaining / 1000);
  const label = [Math.floor(seconds / 60), seconds % 60].map(n => String(n).padStart(2, '0')).join(':');
  const el = $('#abTimer');
  if (el && timer) { el.textContent = label; el.classList.toggle('over', !remaining); }
  for (const clock of $$('.class-clock')) {
    clock.hidden = !timer || !S.team || isAdmin();
    if (!clock.hidden) clock.textContent = (timer.left != null ? '일시정지 ' : '남은 시간 ') + label;
  }
}
setInterval(tmTick, 500);
async function tmAct(action) {
  const d = AD.data;
  if (!d?.timer) return;
  if (action === 'pause' && d.timer.left != null) action = 'resume';
  try {
    await adApi('/admin/timer', {action, step: d.timer.step, classId: d.classId});
    await refresh();
  } catch (e) { toast(e.message); }
}

function adRender() {
  const d = AD.data; if (!d || !AD.key) return;
  if (!$('#tab-admin').hidden) { $('#adBoard').innerHTML = abHTML(d); tmTick(); }
  if (!$('#tab-adset').hidden) adSetRender(d);
  icons();
}

function abScoreTbl(title, rows, cum) {
  return `<div class="ab-card ab-score"><h3>${ic(cum ? 'trophy' : 'flag')}${title}</h3><table class="ab-tbl"><thead><tr><th>순위</th><th>조</th><th class="num">${cum ? '누적' : '점수'}</th><th class="num">맞힘</th><th class="num">속임</th></tr></thead>
    <tbody>${rows.map((r, i) => `<tr><td>${i + 1}</td><td><b>${r.team}조</b></td><td class="num">${r.total}</td><td class="num">${r.correct} / ${r.judgable}</td><td class="num">${r.fooled}</td></tr>`).join('')}</tbody></table></div>`;
}

function abHTML(d) {
  const n = d.teamCount, teams = Array.from({ length: n }, (_, i) => i + 1), pr = d.progress || {}, f = d.round, L = ROUND_LABEL[f], q = d.quiz, asg = d.assignments || {};
  const k = STEP_ORDER.findIndex(([ph, r]) => ph === d.phase && r === f), next = STEP_ORDER[k + 1], prev = STEP_ORDER[k - 1];
  const rdPosts = d.posts.filter(p => !p.seed && p.format === f), postOf = t => rdPosts.find(p => p.team === t);
  const up = teams.filter(t => rdPosts.some(p => p.team === t && p.status === 'approved')), missing = teams.filter(t => !up.includes(t));
  const reviewed = rdPosts.filter(p => p.status === 'approved' && p.reviewed).length, returned = rdPosts.filter(p => p.status === 'returned').length;
  const cur = q && q.postId ? d.posts.find(x => x.id === q.postId) : null, voted = pr.voted || [];
  const waiters = cur ? teams.filter(t => t !== cur.team && !voted.includes(t)) : [];
  const seedIds = new Set(d.posts.filter(p => p.seed && p.format === f).map(p => p.id)), seedDone = {};
  Object.keys(d.judgments || {}).forEach(key => { const i = key.lastIndexOf(':'), pid = key.slice(0, i), t = key.slice(i + 1); if (seedIds.has(pid)) seedDone[t] = (seedDone[t] || 0) + 1; });

  // 위: 지금 단계 + 3라운드 막대 + 다음 버튼
  const sum = d.phase === 'read' ? `예시 ${seedIds.size}개로 연습하는 시간입니다`
    : d.phase === 'make' ? `${n}개 조 중 ${up.length}개 조가 올렸습니다`
    : d.phase === 'judge' ? (q && !q.done && cur ? `문제 ${q.idx + 1} / ${q.total} · 제출 ${voted.length} / ${n - 1}` : q ? '모든 문제가 끝났습니다' : '판별을 시작하면 첫 문제가 열립니다')
    : '라운드 점수가 모든 노트북에 나왔습니다';
  const steps = ROUND_ORDER.map((r, i) => `<div class="ab-rd"><b>${i + 1}라운드 ${ROUND_LABEL[r]}</b>${['read', 'make', 'judge', 'reveal'].map(ph => { const j = STEP_ORDER.findIndex(([a, b]) => a === ph && b === r);
    return j === k ? `<span class="now" aria-current="step">${AB_SHORT[ph]}</span>` : `<button type="button" class="${j < k ? 'done' : ''}" data-step="${ph}:${r}" title="${esc(stepName(ph, r))}(으)로 가기">${AB_SHORT[ph]}</button>`; }).join('')}</div>`).join('');
  const big = (attr, label, icon) => `<button type="button" class="btn btn-primary ab-go" ${attr}>${label}${ic(icon || 'arrow-right')}</button>`;
  let nb = '', note = '', sub = prev ? `<button type="button" class="btn btn-ghost" data-step="${prev.join(':')}">${ic('chevron-left')}이전 단계</button>` : '';
  if (d.phase === 'read') nb = big(`data-step="make:${f}"`, '다음: 만들기 시작');
  else if (d.phase === 'make') { nb = big('data-quiz="start"', '다음: 판별 시작'); note = missing.length ? `아직 안 올린 조 ${missing.length}개 (${teamsText(missing)})` : '모든 조가 올렸습니다'; }
  else if (d.phase === 'judge') {
    if (!q) nb = big('data-quiz="start"', '판별 시작', 'play');
    else if (q.done || !cur) nb = big('data-quiz="next"', '라운드 점수 공개', 'trophy');
    else if (q.open) { nb = big('data-quiz="close"', '마감하고 정답 공개', 'eye'); note = waiters.length ? `제출을 기다리는 조 ${teamsText(waiters)}` : '모든 조가 제출했습니다'; }
    else { nb = big('data-quiz="next"', q.idx + 1 >= q.total ? '라운드 점수 공개' : '다음 문제', q.idx + 1 >= q.total ? 'trophy' : 'arrow-right'); note = '정답과 해설이 모든 노트북에 나왔습니다'; sub = `<button type="button" class="btn btn-ghost" data-quiz="reopen">${ic('rotate-ccw')}다시 열기</button>`; }
    if (q && q.idx > 0 && !q.done) sub = `<button type="button" class="btn btn-ghost" data-quiz="prev">${ic('chevron-left')}이전 문제</button>` + sub;
  }
  else nb = next ? big(`data-step="${next.join(':')}"`, `다음: ${esc(stepName(...next))}`) : '<div class="ab-end">모든 라운드가 끝났습니다</div>';
  sub += `<button type="button" class="btn btn-ghost ab-reset" data-abreset>${ic('rotate-ccw')}전부 초기화</button>`;
  const tm = d.timer || {};
  const tmBox = `<div class="ab-tm"><h3>${ic('timer')}${STEP_LABEL[d.phase]} 남은 시간</h3><div class="ab-timer" id="abTimer">--:--</div>
    <div class="ab-tbtns"><button type="button" class="btn btn-ghost" data-tm="add">+3분</button><button type="button" class="btn btn-ghost" data-tm="pause">${tm.left != null ? '계속' : '멈춤'}</button><button type="button" class="btn btn-ghost" data-tm="reset">다시</button></div></div>`;
  const top = `<div class="ab-card ab-top"><div><div class="ab-now"><h2>${esc(stepName(d.phase, f))}</h2><span>${sum}</span></div><div class="ab-steps">${steps}</div></div>
    ${tmBox}<div class="ab-next">${nb}${note ? `<small>${note}</small>` : ''}${sub ? `<div class="ab-sub">${sub}</div>` : ''}</div></div>`;

  // 왼쪽: 단계에 따라 조 카드 / 판별 현황판 / 점수표
  const cols = n <= 6 ? 3 : 4, dense = n > 8;
  let left;
  if (d.phase === 'read') {
    const seeds = d.posts.filter(p => p.seed && p.format === f).sort((a, b) => a.order - b.order);
    left = `<div class="ab-tgrid ab-minis" style="--cols:${n <= 8 ? 4 : 6}" aria-label="조별 예시 ${L} 진행">${teams.map(t => { const marks = seeds.map(p => { const j = (d.judgments || {})[`${p.id}:${t}`]; return !j ? '' : j.verdict === truthOf(p) ? 'on' : 'no'; }), k = marks.filter(Boolean).length, all = seeds.length > 0 && marks.every(m => m === 'on'); return `<article class="ab-card ab-mini${all ? ' all' : ''}"><header><b>${t}조</b><span>${k}<small> / ${seeds.length}개</small></span></header><div class="ab-seg" role="img" aria-label="맞힘 ${marks.filter(m => m === 'on').length}개, 틀림 ${marks.filter(m => m === 'no').length}개">${marks.map(m => `<i class="${m}"></i>`).join('')}</div></article>`; }).join('')}</div>`;
  } else if (d.phase === 'make') {
    left = `<div class="ab-tgrid${dense ? ' dense' : ''}" style="--cols:${cols}">${teams.map(t => { const a = asg[String(t)], p = postOf(t), ret = p && p.status === 'returned', ok = p && !ret && p.reviewed;
      const pv = !p ? `<div class="ab-pv none"><span class="ph"></span><div>${(d.writingTeams || []).includes(t) ? '작성 시작' : '작성 전'}</div></div>`
        : `<div class="ab-pv">${p.imageId ? `<img src="${imgSrc(p.imageId)}" alt="">` : '<span class="ph"></span>'}<div><span class="t"><b>${esc((p.author || {}).name || '')}</b> · ${esc(p.title || (p.body || '').split('\n')[0] || '')}</span>${ret ? `<span class="ab-chip warn">돌려보냄${p.note ? ' · ' + esc(p.note.slice(0, 16)) : ''}</span>` : `<small>${agoText(p.updatedAt || p.createdAt || Date.now())}${ok ? '' : ' · 검토 전'}</small>`}</div></div>`;
      const acts = !p ? (a ? `<button type="button" class="btn btn-ghost" data-adreassign="${t}">주제 다시 뽑기</button>` : '')
        : `<button type="button" class="btn btn-ghost" data-open="${p.id}" title="크게 보기" aria-label="${t}조 글 크게 보기">${dense ? ic('maximize-2') : '크게 보기'}</button>${ret ? '' : `<button type="button" class="btn btn-ghost" data-adreturn="${p.id}" title="돌려보내기" aria-label="${t}조 글 돌려보내기">${dense ? ic('undo-2') : '돌려보내기'}</button>${ok ? `<button type="button" class="ab-chip real ab-endr" data-adpass="${p.id}" data-undo="1" style="border:0;cursor:pointer" title="누르면 검토 표시를 지웁니다">${ic('check')}검토 끝</button>` : `<button type="button" class="btn ab-pass ab-endr" data-adpass="${p.id}">통과</button>`}`}`;
      return `<article class="ab-card ab-tc${ok ? ' ok' : ret ? ' ret' : ''}"><header><b>${t}조</b>${a ? truthChip(a.truth) : '<span class="ab-chip gray">배정 전</span>'}</header><p class="ab-topic">${esc((a && a.title) || '')}</p>${pv}<footer>${acts}</footer></article>`; }).join('')}</div>`;
  } else if (d.phase === 'judge' && q && cur && !q.done) {
    const truth = truthOf(cur), s = cur.secret || {};
    const dots = teams.map(t => { const j = (d.judgments || {})[`${cur.id}:${t}`];
      const cls = t === cur.team ? 'au' : !j ? '' : !q.revealed ? 'on' : j.verdict === truth ? 'on' : 'no';
      const txt = t === cur.team ? '작성 조' : !j ? '미제출' : !q.revealed ? '제출 완료' : j.verdict === truth ? '맞힘' : '속음';
      return `<i class="${cls}"><b>${t}</b>${txt}</i>`; }).join('');
    left = `<div class="ab-quiz"><div class="ab-card ab-q"><div class="ab-qhd"><span class="no">문제 ${q.idx + 1} / ${q.total}</span><b>${cur.team}조 글</b>${truthChip(truth)}<button type="button" class="btn btn-ghost" data-open="${cur.id}">${ic('maximize-2')}크게 보기</button></div>
        <div class="ab-post">${cur.imageId ? `<img src="${imgSrc(cur.imageId)}" alt="">` : '<span class="ph"></span>'}<div><b>${esc(cur.title || (cur.body || '').split('\n')[0] || '')}</b><small>${esc((cur.author || {}).name || '')} · ${esc(s.topicTitle || '')}</small></div></div>
        <p class="ab-why"><b>${truth === 'real' ? '그대로 쓴 것' : '실제 기록'}</b>${esc(s.clue || '-')}</p></div>
      <div class="ab-card ab-votes"><h3>${ic('users')}제출한 조<span>${voted.length} / ${n - 1}</span></h3><div class="ab-dots">${dots}</div>
        <div class="ab-qlist"><small>문제</small>${Array.from({ length: q.total }, (_, i) => `<span class="${i < q.idx ? 'd' : i === q.idx ? 'n' : ''}">${i + 1}</span>`).join('')}</div></div></div>`;
  } else if (d.phase === 'judge' && !q) {
    left = `<div class="ab-card ab-empty">「판별 시작」을 누르면 모든 노트북에 첫 문제가 뜹니다.</div>`;
  } else {
    left = `<div class="ab-scores">${abScoreTbl(`${roundIdx(f) + 1}라운드 ${L}`, d.roundScores || [], false)}${abScoreTbl('누적', d.scores || [], true)}</div>`;
  }

  return top + `<div class="ab-body">${left}</div>`;
}

document.addEventListener('click', e => { if (e.target.closest('[data-abreset]')) $('#adResetBtn').click(); });

/* 설정 탭: 조 수 · 단계 바로 가기 · 올라온 게시물 지우기 */
function adSetRender(d) {
  const SDESC = { read: f => `예시 ${ROUND_LABEL[f]}로 연습`, make: f => `조마다 ${ROUND_LABEL[f]} 1개`, judge: () => '한 문제씩 동시 판별', reveal: () => '라운드 점수·누적 점수' };
  $('#adPhases').innerHTML = STEP_ORDER.map(([k, f]) => `<button class="ad-phase" data-adphase="${k}:${f}" aria-pressed="${d.phase === k && d.round === f}"><b>${stepName(k, f)}</b><span>${SDESC[k](f)}</span></button>`).join('');
  const n = d.teamCount;
  $('#adTeams').innerHTML = `<div class="tc-step"><button type="button" class="tc-b" data-adteams="${n - 1}" ${n <= 2 ? 'disabled' : ''} aria-label="조 하나 줄이기">${ic('minus')}</button><div class="tc-n"><b>${n}</b>개 조</div><button type="button" class="tc-b" data-adteams="${n + 1}" ${n >= 8 ? 'disabled' : ''} aria-label="조 하나 늘리기">${ic('plus')}</button></div>`
    + `<div class="tc-list" aria-label="아이들 조 선택 화면에 나오는 조">${Array.from({ length: n }, (_, i) => `<span>${i + 1}조</span>`).join('')}</div><p class="tc-note">아이들 조 선택 화면에 이 조들이 나옵니다. 라운드마다 조마다 글 1개를 만듭니다.</p>`;
  const posts = d.posts.filter(p => !p.seed).sort((a, b) => (b.createdAt || 0) - (a.createdAt || 0));
  $('#adTeamCount').textContent = posts.length;
  $('#adPosts').innerHTML = posts.map(p => { const truth = truthOf(p), c = p.counts || { real: 0, fake: 0 };
    return `<div class="ad-post${p.status === 'returned' ? ' returned' : ''}">${p.imageId ? `<img src="${imgSrc(p.imageId)}" alt="">` : '<div class="noimg">글만</div>'}
      <div><div><span class="ad-b team">${p.team}조</span><span class="ad-b ${truth}">${truth === 'real' ? '진짜' : '가짜'}</span><span class="m">${esc(C.FORMATS[p.format]?.label || '')} · ${esc((p.author || {}).name || '')}</span></div>
        <div class="t">${esc(p.title || p.body || '')}</div>${clueBox(p)}<div class="m">판별 진짜 ${c.real} · 가짜 ${c.fake}${p.status === 'returned' ? ` · <b style="color:var(--fake)">돌려보냄</b>${p.note ? ': ' + esc(p.note) : ''}` : ''}</div></div>
      <div style="display:grid;gap:6px"><button class="btn btn-ghost" data-open="${p.id}">보기</button><button class="btn btn-ghost" data-addel="${p.id}" style="color:var(--fake)">삭제</button></div></div>`; }).join('') || '<div class="panel-empty">아직 조가 올린 게시물이 없습니다.</div>';
}

// ---------- 도로랜드 사진첩 ----------
const ALB = { place: '전체', cb: null };
function albumOpen(cb) { ALB.cb = cb || null; ALB.place = '전체'; albumRender(); $('#albumDlg').hidden = false; icons(); }
function albumRender() {
  const list = (S.data && S.data.album) || [];
  const places = ['전체', ...new Set(list.map(x => x.place))];
  $('#albumPlaces').innerHTML = places.map(p => `<button type="button" class="chip" data-album-place="${esc(p)}" aria-pressed="${ALB.place === p}">${esc(p)}</button>`).join('');
  const items = list.filter(x => ALB.place === '전체' || x.place === ALB.place);
  const grid = $('#albumGrid');
  grid.innerHTML = items.length ? items.map(photo => {
    const preview = photo.title ? 'images/album/' + photo.img.replace(/\.jpg$/, '.webp') : imgSrc(photo.img);
    return `<button type="button" class="alb-it" data-album-img="${esc(photo.img)}"><img src="${preview}" alt="" loading="lazy" decoding="async"><span>${esc(photo.title || photo.place)}</span></button>`;
  }).join('')
    : '<div class="panel-empty" style="grid-column:1/-1">사진첩은 만들기 시간에 열립니다.</div>';
  grid.scrollTop = 0;
}

// ---------- 빈칸 틀: 언제 / 어디서 / 무슨 일 / 숫자 / 누가 한 말 ----------
const FRAME_ROWS = [['when', '언제', '예: 12일 오후 3시 40분'], ['where', '어디서', '예: 블루웨이브에서'], ['what', '무슨 일', '예: 열차가 25분 동안 멈췄다'],
  ['num', '숫자', '예: 탑승객 24명이 비상 계단으로 내려왔다'], ['who', '누가', '예: 운영실 관계자'], ['say', '한 말', '예: 다친 사람은 없습니다']];
const FR = { v: {} };
function frameText(v, fmt) {
  const t = k => (v[k] || '').trim(), dot = s => !s ? '' : /[.!?…"”)]$/.test(s) ? s : s + '.';
  const lead = dot([t('when'), t('where'), t('what')].filter(Boolean).join(' ')), num = dot(t('num'));
  if (fmt === 'news') return { body: [lead, num].filter(Boolean).join('\n\n'), quoteText: t('say'), quoteWho: t('say') ? t('who') : '' };
  const q = t('say') ? `${t('who') ? t('who') + ': ' : ''}"${t('say')}"` : '';
  return { body: [lead, num, q].filter(Boolean).join('\n\n'), quoteText: '', quoteWho: '' };
}
function frameOpen() {
  FR.v = {}; $('#frameErr').textContent = '';
  $('#frameRows').innerHTML = FRAME_ROWS.map(([k, l, ph]) => `<div class="field"><label for="fr-${k}">${l}</label><input class="input" id="fr-${k}" data-frame="${k}" maxlength="80" placeholder="${ph}" autocomplete="off"></div>`).join('');
  frameRender(); $('#frameDlg').hidden = false; icons(); setTimeout(() => $('#fr-when').focus(), 30);
}
function frameRender() {
  const r = frameText(FR.v, S.form.format);
  $('#frameOut').innerHTML = r.body || r.quoteText ? esc(r.body) + (r.quoteText ? `<span class="q">"${esc(r.quoteText)}"${r.quoteWho ? ' ' + esc(r.quoteWho) : ''}</span>` : '') : '<span class="ph">빈칸을 채우면 여기에 글이 보입니다.</span>';
}
function frameApply() {
  const f = S.form, r = frameText(FR.v, f.format), t = k => (FR.v[k] || '').trim();
  if (!t('what')) { $('#frameErr').textContent = '무슨 일인지 채워 주세요.'; return; }
  if (f.format === 'news' && !t('num')) { $('#frameErr').textContent = '기사는 숫자 칸도 채워 주세요.'; return; }
  if ((f.body || '').trim() && !confirm('지금 쓴 글을 빈칸 틀 글로 바꿀까요?')) return;
  S.changedWriting = true;
  f.body = r.body; if (f.format === 'news' && r.quoteText) { f.quoteText = r.quoteText; f.quoteWho = r.quoteWho; }
  $('#frameDlg').hidden = true; fillForm(); toast('글에 넣었습니다. 더 고쳐 써도 됩니다.');
}

// ---------- 사진 편집: 자르기 · 밝기 · 흐림 · 글자 · 다른 사진 붙이기 ----------
const PE = { img: null, ov: null, drag: null };
const PE_RATIOS = [['orig', '원본'], ['16:9', '가로 16:9'], ['9:16', '세로 9:16'], ['1:1', '정사각']];
const PE_COLORS = ['#ffffff', '#ffe14d', '#ff4d5e', '#111111'];
const clampN = (v, a, b) => Math.min(b, Math.max(a, v));
function peInit() { Object.assign(PE, { ratio: 'orig', zoom: 1, ox: 0, oy: 0, bright: 100, blur: 0, text: '', tcolor: '#ffffff', tsize: 8, tx: .5, ty: .86, ov: null, ovx: .72, ovy: .3, ovs: .36, drag: null }); }
function peSize() {
  const im = PE.img, r = PE.ratio;
  if (r === '16:9') return [1280, 720]; if (r === '9:16') return [720, 1280]; if (r === '1:1') return [1000, 1000];
  const k = Math.min(1, 1280 / Math.max(im.width, im.height)); return [Math.round(im.width * k), Math.round(im.height * k)];
}
function peDraw() {
  const c = $('#peCanvas'), im = PE.img; if (!im) return;
  const [W, H] = peSize(); if (c.width !== W || c.height !== H) { c.width = W; c.height = H; }
  const x = c.getContext('2d'), s = Math.max(W / im.width, H / im.height) * PE.zoom, w = im.width * s, h = im.height * s;
  PE.ox = clampN(PE.ox, -(w - W) / 2, (w - W) / 2); PE.oy = clampN(PE.oy, -(h - H) / 2, (h - H) / 2);
  const dx = (W - w) / 2 + PE.ox, dy = (H - h) / 2 + PE.oy;
  x.filter = `brightness(${PE.bright}%)`; x.drawImage(im, dx, dy, w, h);   /* 흐림은 가장자리가 비치므로 밑에 한 번 더 깐다 */
  if (PE.blur > 0) { x.filter = `brightness(${PE.bright}%) blur(${(PE.blur * W / 1000).toFixed(1)}px)`; x.drawImage(im, dx, dy, w, h); }
  x.filter = 'none'; PE.ovBox = PE.tBox = null;
  if (PE.ov) { const ow = W * PE.ovs, oh = ow * PE.ov.height / PE.ov.width, ox = W * PE.ovx - ow / 2, oy = H * PE.ovy - oh / 2; x.drawImage(PE.ov, ox, oy, ow, oh); PE.ovBox = [ox, oy, ow, oh]; }
  if (PE.text.trim()) { const fs = Math.round(W * PE.tsize / 100); x.font = `900 ${fs}px "Noto Sans KR", "Malgun Gothic", sans-serif`; x.textAlign = 'center'; x.textBaseline = 'middle'; x.lineJoin = 'round';
    x.lineWidth = Math.max(3, fs / 6); x.strokeStyle = PE.tcolor === '#111111' ? 'rgba(255,255,255,.9)' : 'rgba(0,0,0,.78)'; x.strokeText(PE.text, W * PE.tx, H * PE.ty); x.fillStyle = PE.tcolor; x.fillText(PE.text, W * PE.tx, H * PE.ty);
    const tw = x.measureText(PE.text).width; PE.tBox = [W * PE.tx - tw / 2, H * PE.ty - fs * .6, tw, fs * 1.2]; }
}
function peTools() {
  const rng = (k, l, min, max, step) => `<label class="pe-row"><span>${l}</span><input type="range" data-pe="${k}" min="${min}" max="${max}" step="${step}" value="${PE[k]}" aria-label="${l}"></label>`;
  $('#peTools').innerHTML = `<section><h3>${ic('crop')}자르기</h3><div class="pe-chips">${PE_RATIOS.map(([k, l]) => `<button type="button" data-pe-ratio="${k}" aria-pressed="${PE.ratio === k}">${l}</button>`).join('')}</div>${rng('zoom', '확대', 1, 3, .05)}<p class="pe-hint">사진을 끌면 보이는 곳이 바뀝니다.</p></section>
    <section><h3>${ic('sun')}밝기와 흐림</h3>${rng('bright', '밝기', 40, 170, 1)}${rng('blur', '흐림', 0, 14, .5)}</section>
    <section><h3>${ic('type')}글자 넣기</h3><input class="input" data-pe="text" maxlength="24" placeholder="예: 속보, 실화, 12일 오후 3시" value="${esc(PE.text)}" aria-label="사진에 넣을 글자">
      <div class="pe-sws">${PE_COLORS.map(c => `<button type="button" data-pe-color="${c}" style="background:${c}" aria-pressed="${PE.tcolor === c}" aria-label="글자 색 ${c}"></button>`).join('')}</div>${rng('tsize', '크기', 4, 18, .5)}<p class="pe-hint">글자도 끌어서 옮깁니다.</p></section>
    <section><h3>${ic('layers')}다른 사진 붙이기</h3><div class="pe-chips"><button type="button" data-plus="edit-overlay">${ic('images')}사진첩에서 고르기</button>${PE.ov ? `<button type="button" data-plus="edit-overlay-off">떼기</button>` : ''}</div>${PE.ov ? rng('ovs', '크기', .12, .9, .01) + '<p class="pe-hint">붙인 사진을 끌어서 옮깁니다.</p>' : ''}</section>`;
  icons();
}
function editOpen() {
  const form = S.form, id = form?.imageId; if (!id) return;
  const im = new Image(); im.onload = () => { if (S.form !== form || S.data.phase !== 'make') return; PE.img = im; peInit(); $('#editErr').textContent = ''; $('#editDlg').hidden = false; peTools(); peDraw(); };
  im.onerror = () => toast('사진을 열지 못했습니다.'); im.src = imgSrc(id);
}
async function editSave() {
  const form = S.form, b = $('[data-plus="edit-save"]'); b.disabled = true;
  try { const r = await api('/upload', { team: S.team, dataUrl: $('#peCanvas').toDataURL('image/jpeg', .86) }); if (S.form === form && S.data.phase === 'make') { S.changedWriting = true; form.imageId = r.imageId; $('#editDlg').hidden = true; fillForm(); toast('편집한 사진을 넣었어요.'); } }
  catch (e) { $('#editErr').textContent = e.message || '사진을 저장하지 못했습니다.'; }
  b.disabled = false;
}
{ const c = $('#peCanvas'), pt = e => { const r = c.getBoundingClientRect(); return [(e.clientX - r.left) * c.width / r.width, (e.clientY - r.top) * c.height / r.height]; }, hit = (b, x, y) => b && x >= b[0] && x <= b[0] + b[2] && y >= b[1] && y <= b[1] + b[3];
  c.addEventListener('pointerdown', e => { const [x, y] = pt(e); PE.drag = { x, y, what: hit(PE.tBox, x, y) ? 'text' : hit(PE.ovBox, x, y) ? 'ov' : 'pan' }; c.setPointerCapture(e.pointerId); });
  c.addEventListener('pointermove', e => { const d = PE.drag; if (!d) return; const [x, y] = pt(e), mx = x - d.x, my = y - d.y; d.x = x; d.y = y;
    if (d.what === 'text') { PE.tx = clampN(PE.tx + mx / c.width, .05, .95); PE.ty = clampN(PE.ty + my / c.height, .05, .95); }
    else if (d.what === 'ov') { PE.ovx = clampN(PE.ovx + mx / c.width, 0, 1); PE.ovy = clampN(PE.ovy + my / c.height, 0, 1); }
    else { PE.ox += mx; PE.oy += my; }
    peDraw(); });
  ['pointerup', 'pointercancel'].forEach(ev => c.addEventListener(ev, () => { PE.drag = null; })); }

// ---------- 미션 안내 ----------
const MI = { i: 0 };
const MISSION_PHOTOS = {
  'r-coaster-stop': '꼭대기를 지나는 롤러코스터 열차', 'r-popup': '손바닥에 올린 관람차 기념품',
  'r-giraffe': '아기 기린의 얼굴', 'r-filming': '가까이서 본 관람차 한 칸', 'r-harmonia-stop': '공연장 음향 조정대',
  'f-event-account': '놀이기구 앞에서 든 입장권', 'f-new-menu': '노란 트럭 앞 갓 구운 츄러스',
  'f-pass': '문 사이에 있는 빨간 매표소', 'f-ghost-ride': '어두운 통로 끝의 불빛', 'f-wheel-rescue': '낮에 본 대관람차 전체 모습',
  'r-drone-rehearsal': '밤하늘에 모인 드론 불빛', 'r-wheel-lights': '낮에 본 대관람차 전체 모습', 'r-wait': '절벽으로 향하는 롤러코스터',
  'r-pumpkin-square': '가을 축제에 모아 둔 호박', 'r-island-run': '길을 따라 함께 달리는 사람들',
  'f-looping-ship': '바다 위 바이킹', 'f-swimming-elephant': '물에 들어간 코끼리 무리',
  'f-secret-tunnel': '풍선이 가득한 거리 퍼레이드', 'f-celebrity': '무대에서 기타를 연주하는 사람', 'f-fireworks': '밤하늘에 터진 불꽃놀이',
  'r-bench-tortoise': '풀숲에서 발견한 거북이', 'r-dog-stroller': '유모차를 탄 강아지', 'r-million': '관람차 앞에서 찍은 가족사진',
  'r-fog-voucher': '안개로 뿌옇게 변한 창밖', 'r-typhoon-refund': '먹구름 아래 닫힌 철문', 'f-drive-safari': '동물을 보러 가는 사파리 지프',
  'f-pizza-delivery': '배달 상자에 담긴 피자', 'f-midnight-boat': '밤에 불이 켜진 선착장', 'f-egg-hunt': '색칠한 달걀이 담긴 바구니',
  'f-zoo-sleepover': '해 질 무렵 불을 밝힌 텐트'
};
const MISSION_STEPS = {
  news: ['글 쓰는 순서', ['제목', '무엇이 가장 눈길을 끌지 생각하고 제목을 지어요.'], ['첫 문단', '언제, 어디서 무슨 일이 있었는지 알려 줘요.'], ['둘째 문단', '그 뒤에 어떤 일이 있었는지 이어 써요.']],
  shorts: ['쇼츠 만드는 순서', ['촬영 또는 업로드', '현장에서 찍거나 기기에 있는 영상을 골라요.'], ['장면 편집', '쓸 부분만 남기고 순서를 정한 뒤 자막을 붙여요.'], ['소리와 재생', '원본 소리와 배경음악의 크기를 맞추고 재생해 봐요.']],
  story: ['스토리 만드는 순서', ['첫 장면', '친구에게 가장 먼저 하고 싶은 말로 시작해요.'], ['다음 장면', '영상을 잘라 잇거나 ‘장 추가’로 사진과 글을 이어 보세요.'], ['소리와 미리보기', '배경음악을 고르고 장마다 넘겨 보세요.']]
};
function missionFacts(a, fact) {
  const stats = a.topicId === 'r-coaster-stop' && fact.match(/^블루웨이브가 멈춘 뒤 ([\d,]+)분 만에 ([\d,]+)명이 비상계단으로 내려왔다\. 다친 사람은 없었다\.$/);
  if (stats) return `<h3>블루웨이브에서 실제로 일어난 일</h3><dl class="mi-figures">${[[stats[1],'분','멈춘 시간'],[stats[2],'명','비상계단으로 하차'],['0','명','다친 사람']].map(([n,u,label]) => `<div><dt>${label}</dt><dd>${n}<small>${u}</small></dd></div>`).join('')}</dl>`;
  return `<h3>${a.truth === 'real' ? '꼭 넣을 사실' : '기록부에 적힌 실제 내용'}</h3><p>${esc(fact)}</p>`;
}
function miRender() {
  const a = S.data.assignment, fmt = curRound(), real = a.truth === 'real';
  const mission = C.MISSION[a.truth];
  const [order, ...steps] = MISSION_STEPS[fmt];
  const fact = (real ? a.keep : a.catch) || a.brief || '';
  const round = `${roundIdx(fmt) + 1}라운드 · ${ROUND_LABEL[fmt]}`;
  const album = S.data.album || [];
  const photo = album.find(p => p.title === MISSION_PHOTOS[a.topicId]) || album.find(p => p.title === '맑은 날의 놀이공원 정문');
  const fullTitle = a.title || '우리 조 사건';
  const parts = fullTitle.match(/^(.+?[.!?])\s+(.+)$/u);
  const title = parts ? parts[1] : fullTitle, sub = parts?.[2];
  const tag = `<span class="mi-tag"><b>${S.team}조 미션</b>${esc(round)}</span>`;
  const content = `<div class="mi-split mi-one"><section class="mi-poster">${photo ? `<img src="${esc(imgSrc(photo.img))}" alt="">` : ''}${tag}<div class="mi-caption"><span>우리 조 주제</span><h2 id="miTitle">${esc(title)}</h2>${sub ? `<p>${esc(sub)}</p>` : ''}</div></section>
    <section class="mi-brief"><div class="mi-label">${ic('pen-line')}${mission.team}</div><h3 class="mi-task">${mission.aim}</h3>${a.desc ? `<p class="mi-desc">${esc(a.desc)}</p>` : ''}
      ${fact ? `<section class="mi-facts">${missionFacts(a, fact)}${a.doc ? `<a class="mi-doc" href="${esc(docUrl(a.doc))}" target="_blank" rel="noopener">${ic('file-text')}기록부 문서 열기</a>` : ''}</section>` : ''}
      <ol class="tg-steps mi-steps" aria-label="${order}">${steps.map(([label,how]) => `<li><b>${label}</b><span>${how}</span></li>`).join('')}</ol>
      <p class="mi-score">다른 조가 <strong>‘${real ? '가짜' : '진짜'}’</strong>를 고르면 그 조마다 1점을 받아요.</p></section></div>`;
  $('#miBox').innerHTML = `<div class="mi-scroll">${content}</div><div class="mi-foot"><div class="mi-actions"><button type="button" class="btn btn-primary" data-plus="mi-close">${fmt==='news' ? '글 쓰러 가기' : ROUND_LABEL[fmt]+' 만들기'}${ic('arrow-right')}</button></div></div>`;
  const img = $('#miBox .mi-poster img');
  if (img) img.onerror = () => { img.hidden = true; };
  icons();
  $('#miBox').focus({preventScroll:true});
}
{
  const dlg = document.createElement('div');
  dlg.className = 'modal'; dlg.id = 'miDlg'; dlg.hidden = true;
  dlg.setAttribute('role','dialog'); dlg.setAttribute('aria-modal','true'); dlg.setAttribute('aria-labelledby','miTitle');
  dlg.innerHTML = '<div class="modal-box mi-box" id="miBox" tabindex="-1"></div>';
  document.body.appendChild(dlg);
  dlg.addEventListener('keydown', e => {
    if (e.key !== 'Tab') return;
    const actions = dlg.querySelectorAll('button,a[href]'), first = actions[0], last = actions[actions.length-1];
    if (e.shiftKey && (document.activeElement === first || document.activeElement === $('#miBox'))) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  });
  const old = tutShow;
  tutShow = (ph, force) => {
    if (ph !== 'make' || !S.team || S.screen || isAdmin() || !S.data?.assignment) return old(ph, force);
    const key = tutKey(ph), visit = guideVisit();
    if (!force && load(key) === visit) return;
    store(key,visit); MI.i = 0; dlg.hidden = false; miRender();
  };
}

const cameraDialog = $('#cameraDialog'), cameraView = $('#cameraView');
let cameraRequest = 0;
function stopCamera() {
  cameraRequest++;
  if (cameraView.srcObject) {
    cameraView.srcObject.getTracks().forEach(track => track.stop());
    cameraView.srcObject = null;
  }
  $('#cameraCapture').disabled = true;
}
cameraDialog.addEventListener('close', stopCamera);
window.addEventListener('pagehide', () => { if (cameraDialog.open) cameraDialog.close(); stopCamera(); });
$('#cameraClose').onclick = () => cameraDialog.close();
$('#cameraOpen').onclick = async () => {
  const request = ++cameraRequest;
  const status = $('#cameraStatus');
  cameraDialog.showModal();
  status.textContent = '카메라 연결을 허용해 주세요.';
  try {
    const stream = await navigator.mediaDevices.getUserMedia({video: true, audio: false});
    if (!cameraDialog.open || request !== cameraRequest) { stream.getTracks().forEach(track => track.stop()); return; }
    cameraView.srcObject = stream;
    await cameraView.play();
    if (request !== cameraRequest) return;
    status.textContent = '촬영할 물건을 화면에 맞추세요.';
    $('#cameraCapture').disabled = false;
  } catch (_) {
    if (request !== cameraRequest) return;
    stopCamera();
    status.textContent = '카메라를 열 수 없어요. 창을 닫고 사진첩이나 내 사진을 이용하세요.';
  }
};
$('#cameraCapture').onclick = async () => {
  const form = S.form;
  if (!cameraView.videoWidth || !cameraDialog.open) return;
  const canvas = document.createElement('canvas');
  canvas.width = cameraView.videoWidth; canvas.height = cameraView.videoHeight;
  canvas.getContext('2d').drawImage(cameraView, 0, 0);
  cameraDialog.close(); stopCamera();
  const photo = await new Promise(resolve => canvas.toBlob(resolve, 'image/jpeg', .85));
  if (photo && form === S.form) await uploadFile(photo);
};

// ---------- 누르기·입력 ----------
document.addEventListener('click', e => {
  const tm = e.target.closest('[data-tm]'); if (tm) { tmAct(tm.dataset.tm); return; }
  const ap = e.target.closest('[data-album-place]'); if (ap) { ALB.place = ap.dataset.albumPlace; albumRender(); return; }
  const ai = e.target.closest('[data-album-img]');
  if (ai) { const id = ai.dataset.albumImg, cb = ALB.cb; $('#albumDlg').hidden = true; ALB.cb = null; if (cb) cb(id); else { S.changedWriting = true; S.form.imageId = id; fillForm(); } return; }
  const pr = e.target.closest('[data-pe-ratio]'); if (pr) { PE.ratio = pr.dataset.peRatio; PE.ox = PE.oy = 0; peTools(); peDraw(); return; }
  const pc = e.target.closest('[data-pe-color]'); if (pc) { PE.tcolor = pc.dataset.peColor; peTools(); peDraw(); return; }
  if (['albumDlg', 'frameDlg', 'editDlg'].includes(e.target.id)) { e.target.hidden = true; return; }   /* 바깥을 누르면 닫힘 */
  const b = e.target.closest('[data-plus]'); if (!b) return;
  const a = b.dataset.plus;
  if (a === 'album-open') albumOpen();
  else if (a === 'album-close') { $('#albumDlg').hidden = true; ALB.cb = null; }
  else if (a === 'frame-open') frameOpen();
  else if (a === 'frame-close') $('#frameDlg').hidden = true;
  else if (a === 'frame-apply') frameApply();
  else if (a === 'edit-open') editOpen();
  else if (a === 'edit-close') $('#editDlg').hidden = true;
  else if (a === 'edit-reset') { peInit(); peTools(); peDraw(); }
  else if (a === 'edit-save') editSave();
  else if (a === 'edit-overlay') albumOpen(id => { const im = new Image(); im.onload = () => { PE.ov = im; peTools(); peDraw(); }; im.src = imgSrc(id); });
  else if (a === 'edit-overlay-off') { PE.ov = null; peTools(); peDraw(); }
  else if (a === 'mi-close') {
    $('#miDlg').hidden = true;
    if (S.data.phase === 'make' && S.team && S.tab !== 'make') { S.fmt = curRound(); showTab('make'); }
    $('#makeHead [data-act="tut-again"]')?.focus({preventScroll:true});
  }
});
document.addEventListener('input', e => {
  const fr = e.target.dataset && e.target.dataset.frame; if (fr) { FR.v[fr] = e.target.value; $('#frameErr').textContent = ''; frameRender(); return; }
  const pe = e.target.dataset && e.target.dataset.pe; if (pe) { PE[pe] = pe === 'text' ? e.target.value : +e.target.value; peDraw(); }
});
// 사용자 정의 대화상자는 열었던 버튼을 기억하고 키보드 초점을 맨 위 창에 둔다.
const dialogOpeners = new Map();
const dialogControls = dlg => [...dlg.querySelectorAll('button:not(:disabled), a[href], input:not(:disabled), textarea:not(:disabled), select:not(:disabled), [tabindex="0"]')]
  .filter(el => el.getClientRects().length && !el.closest('[inert]'));
function topFeedDialog() {
  let top = null, highest = -Infinity;
  for (const dlg of document.querySelectorAll('[role="dialog"]:not([hidden])')) {
    if (!dlg.getClientRects().length) continue;
    const level = parseInt(getComputedStyle(dlg).zIndex) || 0;
    if (level >= highest) { top = dlg; highest = level; }
  }
  return top;
}
const dialogWatcher = new MutationObserver(records => {
  for (const dlg of new Set(records.map(record => record.target))) {
    if (!dlg.hidden && !dialogOpeners.has(dlg)) {
      dialogOpeners.set(dlg, document.activeElement);
      if (topFeedDialog() === dlg && !dlg.contains(document.activeElement)) dialogControls(dlg)[0]?.focus({preventScroll:true});
    } else if (dlg.hidden && dialogOpeners.has(dlg)) {
      const opener = dialogOpeners.get(dlg); dialogOpeners.delete(dlg);
      const next = topFeedDialog();
      if (opener?.getClientRects().length && (!next || next.contains(opener))) opener.focus({preventScroll:true});
      else if (next && !next.contains(document.activeElement)) dialogControls(next)[0]?.focus({preventScroll:true});
      else if (!next && opener?.dataset.open) document.querySelector('[data-open="' + CSS.escape(opener.dataset.open) + '"]')?.focus({preventScroll:true});
    }
  }
});
document.querySelectorAll('[role="dialog"]:not(dialog)').forEach(dlg => dialogWatcher.observe(dlg, {attributes:true, attributeFilter:['hidden']}));
document.addEventListener('keydown', e => {
  if (!['Tab','Escape'].includes(e.key) || document.querySelector('dialog[open]')) return;
  const dlg = topFeedDialog(); if (!dlg) return;
  if (e.key === 'Escape' && ['albumDlg','editDlg','frameDlg'].includes(dlg.id)) {
    e.preventDefault(); e.stopImmediatePropagation(); dlg.hidden = true;
    if (dlg.id === 'albumDlg') ALB.cb = null;
  }
  if (e.key !== 'Tab') return;
  const items = dialogControls(dlg), first = items[0], last = items.at(-1);
  if (!first) { e.preventDefault(); return; }
  if (!dlg.contains(document.activeElement) || (e.shiftKey ? document.activeElement === first : document.activeElement === last)) {
    e.preventDefault(); (e.shiftKey ? last : first).focus();
  }
}, true);
