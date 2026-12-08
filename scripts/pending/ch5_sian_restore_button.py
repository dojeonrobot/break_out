"""환원 버튼 시안 그림: 실제 연구실 화면에 시안 스타일만 얹어 찍는다(페이지는 고치지 않는다).
사용: python -X utf8 ch5_sian_restore_button.py <그림 폴더>   (정적 서버 8131 필요)"""
import asyncio, pathlib, sys
from playwright.async_api import async_playwright
from PIL import Image, ImageDraw, ImageFont

OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
REPO = pathlib.Path(__file__).resolve().parents[2]
URL = 'http://127.0.0.1:8131/chapter05/index.html?team=12'
GPU = ["--use-gl=angle", "--use-angle=d3d11", "--ignore-gpu-blocklist"]
HOOK = "const tutWorld = goWorld;"
VN = "!!document.getElementById('vn').dataset.on"
CLIP = {'x': 240, 'y': 330, 'width': 800, 'height': 470}

CSS = """
#lrLaunch.v2{gap:10px;bottom:calc(1.6vh + env(safe-area-inset-bottom,0px))}
#lrLaunch.v2 .base{position:relative;display:grid;place-items:center;width:clamp(150px,16.5vw,200px);aspect-ratio:1;border-radius:50%;
  background:radial-gradient(circle at 50% 36%,#26374e 0,#101a29 58%,#070c14 100%);
  box-shadow:inset 0 3px 0 rgba(255,255,255,.12),inset 0 -8px 16px rgba(0,0,0,.7),0 0 0 3px #2f435d,0 0 0 10px #0a111b,0 20px 34px rgba(0,0,0,.65)}
#lrLaunch.v2 .base::before{content:'';position:absolute;inset:6%;border-radius:50%;background:repeating-conic-gradient(from -1.5deg,rgba(127,233,255,.6) 0 3deg,transparent 3deg 15deg);
  -webkit-mask:radial-gradient(circle,transparent 0 62%,#000 63% 70%,transparent 71%);mask:radial-gradient(circle,transparent 0 62%,#000 63% 70%,transparent 71%)}
#lrLaunch.v2 .base::after{content:'';position:absolute;inset:15%;border-radius:50%;background:#03060b;box-shadow:inset 0 10px 16px #000,0 1px 0 rgba(255,255,255,.08)}
#lrLaunch.v2 .cap{position:relative;z-index:2;display:grid;place-items:center;width:60%;aspect-ratio:1;border-radius:50%;
  background:radial-gradient(circle at 36% 26%,#eaffff 0,#93ecff 24%,#27a9d8 66%,#0e6088 100%);
  box-shadow:0 13px 0 #073a54,0 18px 20px rgba(0,0,0,.6),inset 0 -7px 12px rgba(6,52,75,.45),inset 0 3px 2px rgba(255,255,255,.75);
  transform:translateY(-9px);font:900 clamp(26px,3.1vw,38px) var(--sans);font-style:normal;color:#05283c;letter-spacing:.06em;text-indent:.06em}
#lrLaunch.v2 b{font:800 clamp(16px,1.7vw,20px) var(--sans);color:#dff9ff;background:rgba(8,21,39,.92);border:2px solid #7fe9ff;padding:8px 20px;border-radius:999px;white-space:nowrap}
#lrLaunch.v2 .tap,#lrLaunch.v2 .rg,#lrLaunch.v2 .prog{display:none}
/* 누르는 중 */
#lrLaunch.v2.s-down .cap{transform:translateY(5px);filter:brightness(.8);box-shadow:0 0 0 #073a54,0 2px 4px rgba(0,0,0,.7),inset 0 8px 14px rgba(4,36,54,.7)}
#lrLaunch.v2.s-down .tap{display:block;position:absolute;z-index:3;left:50%;top:50%;width:34%;aspect-ratio:1;margin:-13% 0 0 -17%;border-radius:50%;background:rgba(255,255,255,.3);border:3px solid rgba(255,255,255,.85)}
/* 누른 직후 */
#lrLaunch.v2.s-burst .cap{transform:translateY(-9px);background:radial-gradient(circle at 42% 34%,#fff 0,#e9feff 40%,#8feaff 78%,#35b7e4 100%);
  box-shadow:0 13px 0 #0b5d84,0 0 54px 16px rgba(159,246,255,.75),inset 0 3px 2px #fff}
#lrLaunch.v2.s-burst .rg{display:block;position:absolute;left:50%;top:50%;border-radius:50%;border:5px solid rgba(191,246,255,.75);transform:translate(-50%,-50%) scaleY(.42)}
#lrLaunch.v2.s-burst .rg.r1{width:210%;aspect-ratio:1}#lrLaunch.v2.s-burst .rg.r2{width:360%;aspect-ratio:1;border-width:3px;border-color:rgba(127,233,255,.4)}
#lrLaunch.v2.s-burst b{color:#06111a;background:#9ff6ff}
#labRoom.sian-burst .keys i{background:var(--cy);box-shadow:0 0 8px var(--cy)}
#labRoom .sianFlash{position:absolute;inset:0;z-index:5;pointer-events:none;display:none;background:radial-gradient(ellipse 60% 50% at 50% 86%,rgba(191,246,255,.42),rgba(127,233,255,.12) 55%,transparent 80%)}
#labRoom.sian-burst .sianFlash{display:block}
/* B안: 꾹 눌러 채우기 */
#lrLaunch.v2.b .prog{display:block;position:absolute;inset:-7%;z-index:1;transform:rotate(-90deg)}
#lrLaunch.v2.b .prog circle{fill:none;stroke-width:2.2}#lrLaunch.v2.b.s-idle .prog .fi{display:none}
#lrLaunch.v2.b .prog .tr{stroke:rgba(127,233,255,.18)}#lrLaunch.v2.b .prog .fi{stroke:#bff6ff;stroke-linecap:round;stroke-dasharray:100;stroke-dashoffset:100}
#lrLaunch.v2.b.s-down .prog .fi{stroke-dashoffset:38}#lrLaunch.v2.b.s-burst .prog .fi{stroke-dashoffset:0}
"""
SET = """([variant, state, plate])=>{ const b = document.getElementById('lrLaunch'), R = document.getElementById('labRoom');
  if(!R.querySelector('.sianFlash')){ const f = document.createElement('div'); f.className = 'sianFlash'; R.appendChild(f); }
  b.getAnimations({subtree:true}).forEach(a=> a.cancel());
  if(variant === 'now'){ b.className = state === 'down' ? 'down' : ''; b.innerHTML = '<i style="animation:none"></i><b>환원 시작</b>'; R.classList.remove('sian-burst'); return; }
  b.className = 'v2 ' + (variant === 'b' ? 'b ' : '') + 's-' + state;
  b.innerHTML = `<span class="base"><svg class="prog" viewBox="0 0 36 36"><circle class="tr" cx="18" cy="18" r="15.9"/><circle class="fi" cx="18" cy="18" r="15.9" pathLength="100"/></svg><span class="rg r1"></span><span class="rg r2"></span><i class="cap">환원</i><span class="tap"></span></span><b>${plate}</b>`;
  R.classList.toggle('sian-burst', state === 'burst'); }"""
ROWS = [('now', '지금', [('idle', '대기', ''), ('down', '누르는 순간', '')]),
        ('a', 'A안  한 번 누르기', [('idle', '대기', '눌러서 환원 시작'), ('down', '누르는 순간 (깊게 들어감)', '눌러서 환원 시작'), ('burst', '누른 직후 (빛 고리가 퍼짐)', '환원 시작')]),
        ('b', 'B안  꾹 눌러 채우기', [('idle', '대기', '꾹 눌러서 환원 시작'), ('down', '누르고 있는 동안 (고리가 참)', '꾹 눌러서 환원 시작'), ('burst', '다 찬 순간', '환원 시작')])]


async def main():
    pw = await async_playwright().start()
    br = await pw.chromium.launch(args=GPU)
    ctx = await br.new_context(viewport={'width': 1280, 'height': 800}, device_scale_factor=1.25, reduced_motion='no-preference')
    await ctx.add_init_script("localStorage.setItem('void-reset','9999999999999');localStorage.setItem('void-sound','0');")
    await ctx.route('**/api/void/**', lambda r: r.abort())
    src = (REPO / 'chapter05/index.html').read_text(encoding='utf-8')
    src = src.replace(HOOK, HOOK + " window.__t = new Proxy({}, {get:(_, k)=> eval(String(k))});")
    await ctx.route('**/chapter05/index.html*', lambda rt: rt.fulfill(status=200, content_type='text/html; charset=utf-8', body=src))
    pg = await ctx.new_page(); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)[:300]))
    await pg.goto(URL, wait_until='load', timeout=120000)
    for _ in range(240):
        if await pg.evaluate('!!(window.__dbg&&window.__dbg.setWorld&&window.__t)'): break
        await asyncio.sleep(.5)
    ev = pg.evaluate
    await ev("__dbg.tutEnd&&__dbg.tutEnd()")
    await pg.add_style_tag(content='#teamPick{display:none!important}')
    await ev("()=>{ __dbg.setWorld('island', true); }"); await asyncio.sleep(5)
    await ev("""()=>{ __t.MISSION_E.forEach(m=> __t.SCANS.push({id:'rec-' + m.id, mission:m.id, team:12, caption:'', author:'', captured:Date.now(), url:'', thumb:'', file:''}));
      __dbg.quest().set(['q1','q2','q3','q4','q5']); __t.rebuildIndex(); __t.rescan(); }""")
    await asyncio.sleep(2)
    await ev("()=>{ void __t.simLaunch(__t.STORY.restoreLaunch, '환원 시작', false); }")
    for _ in range(80):
        if await ev("__simLaunch()") == 'button': break
        if await ev(VN): await ev("__dbg.quest().next()")
        await asyncio.sleep(.25)
    await asyncio.sleep(1)
    await pg.add_style_tag(content=CSS)
    cells = []
    for v, title, states in ROWS:
        row = []
        for st, cap, plate in states:
            await ev(SET, [v, st, plate]); await asyncio.sleep(.35)
            p = OUT / f'{v}_{st}.png'; await pg.screenshot(path=str(p), clip=CLIP); row.append((cap, p))
        cells.append((title, row))
    print('errors:', errors, flush=True)
    await br.close(); await pw.stop()

    W, H, PAD, HEAD = 1000, 588, 24, 64
    f1 = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 34); f2 = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 24)
    sheet = Image.new('RGB', (PAD + 3 * (W + PAD), PAD + len(cells) * (HEAD + H + 44 + PAD)), '#f4f6f8'); d = ImageDraw.Draw(sheet); y = PAD
    for title, row in cells:
        d.text((PAD, y + 8), title, font=f1, fill='#10202e'); y += HEAD
        for i, (cap, p) in enumerate(row):
            im = Image.open(p).convert('RGB').resize((W, H)); x = PAD + i * (W + PAD); sheet.paste(im, (x, y)); d.text((x + 4, y + H + 6), cap, font=f2, fill='#34475a')
        y += H + 44 + PAD
    sheet = sheet.resize((sheet.width * 2 // 3, sheet.height * 2 // 3), Image.LANCZOS)
    sheet.save(OUT / 'sheet.png'); print('sheet', sheet.size, flush=True)

asyncio.run(main())
