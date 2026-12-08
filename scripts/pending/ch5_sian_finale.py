"""마지막 완료 화면(SCAN BREAK COMPLETE 도장) 시안 그림: 실제 페이지의 마지막 카드에 시안 스타일만 얹어 찍는다(페이지는 고치지 않는다).
사용: python -X utf8 ch5_sian_finale.py <그림 폴더>   (정적 서버 8131 필요)"""
import asyncio, pathlib, sys
from playwright.async_api import async_playwright
from PIL import Image, ImageDraw, ImageFont

OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
REPO = pathlib.Path(__file__).resolve().parents[2]
URL = 'http://127.0.0.1:8131/chapter05/index.html?team=12'
GPU = ["--use-gl=angle", "--use-angle=d3d11", "--ignore-gpu-blocklist"]
HOOK = "const tutWorld = goWorld;"

CSS = """
#cinemaEnd.fin{background:radial-gradient(ellipse 80% 70% at 50% 46%,#0d2038 0,#050c1a 62%,#02050d 100%);overflow:hidden}
#cinemaEnd.fin .in{gap:0;animation:none;position:relative;z-index:1;width:min(92vw,900px);justify-items:center}
#cinemaEnd.fin .in>small,#cinemaEnd.fin .epi,#cinemaEnd.fin .epig{display:none}
#cinemaEnd.fin h1{margin:0;font:800 clamp(26px,4.2vw,50px)/1.2 var(--sans);letter-spacing:-.01em;color:#fff;word-break:keep-all}
#cinemaEnd.fin .sub{display:none;font:600 clamp(12px,1.3vw,15px) var(--mono);letter-spacing:.34em;text-indent:.34em;color:#7fb4c8;margin-bottom:14px}
#cinemaEnd.fin .stampBox{position:relative;display:grid;place-items:center;margin:0 0 clamp(18px,3.5vh,34px);height:clamp(260px,48vh,400px);order:-1}
#cinemaEnd.fin .stamp{--ink:#ff5a4d;display:grid;justify-items:center;gap:2px;padding:.34em .7em .3em;border:.14em solid var(--ink);border-radius:.22em;color:var(--ink);
  font:800 clamp(60px,10.5vw,132px)/1 var(--mono);letter-spacing:.08em;text-indent:.08em;transform:rotate(-7deg);box-shadow:inset 0 0 0 .05em #050c1a,inset 0 0 0 .1em var(--ink);filter:url(#stampRough)}
#cinemaEnd.fin .stamp small{font:700 .36em var(--mono);letter-spacing:.5em;text-indent:.5em;color:var(--ink)}
#cinemaEnd.fin.cy .stamp{--ink:#9ff6ff}
#cinemaEnd.fin #cinemaX{margin-top:clamp(22px,4vh,40px)}
#cinemaEnd.fin .ring{position:absolute;left:50%;top:50%;width:120%;aspect-ratio:2.6;border-radius:50%;border:3px solid rgba(255,255,255,.55);transform:translate(-50%,-50%) rotate(-7deg);display:none}
#cinemaEnd.fin .flash{position:absolute;inset:0;background:#fff;opacity:0;pointer-events:none}
/* 1: 제목만 / 2: 도장이 내려오는 중 / 3: 찍히는 순간 / 4: 찍힌 뒤 */
#cinemaEnd.fin.s2 h1,#cinemaEnd.fin.s3 h1,#cinemaEnd.fin.s2 #cinemaX,#cinemaEnd.fin.s3 #cinemaX{visibility:hidden}
#cinemaEnd.fin.s2 .stamp{transform:rotate(-15deg) scale(2.5);opacity:.4;filter:blur(5px)}
#cinemaEnd.fin.s3 .stamp{transform:rotate(-7deg) scale(.95);filter:url(#stampRough) brightness(1.5)}
#cinemaEnd.fin.s3 .ring{display:block}
#cinemaEnd.fin.s3 .flash{opacity:.16}
#cinemaEnd.fin.s3 .in{transform:translate(5px,7px)}
"""
SVG = """<svg width="0" height="0" style="position:absolute"><filter id="stampRough" x="-5%" y="-10%" width="110%" height="120%"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="4" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="2" result="d"/><feTurbulence type="fractalNoise" baseFrequency=".02 .05" numOctaves="3" seed="11" result="m"/><feColorMatrix in="m" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -9 7.4" result="a"/><feComposite in="d" in2="a" operator="in"/></filter></svg>"""
SET = """([variant, state, svg])=>{ const e = document.getElementById('cinemaEnd');
  e.getAnimations({subtree:true}).forEach(a=> a.cancel());
  if(variant === 'now'){ e.className = ''; return; }
  e.className = 'fin ' + state + (variant === 'b' ? ' cy' : '');
  if(!e.querySelector('.stampBox')){ e.insertAdjacentHTML('afterbegin', svg + '<div class="flash"></div>');
    e.querySelector('h1').insertAdjacentHTML('beforebegin', '<div class="sub">MISSION REPORT</div>');
    e.querySelector('h1').insertAdjacentHTML('afterend', '<div class="stampBox"><span class="ring"></span><div class="stamp"><small>SCAN BREAK</small>COMPLETE</div></div>'); }
  e.querySelector('h1').textContent = '일루아 환원 작전 성공'; }"""
ROWS = [('a', 'A안  붉은 도장', [('s2', '1. 영상이 끝나면 도장이 내려옴'), ('s3', '2. 쾅 (화면 흔들림, 번쩍, 소리)'), ('s4', '3. 이어서 제목과 버튼이 뜸')]),
        ('b', 'B안  청록 도장', [('s2', '1. 도장이 내려옴'), ('s3', '2. 쾅'), ('s4', '3. 제목과 버튼')])]


async def main():
    pw = await async_playwright().start()
    br = await pw.chromium.launch(args=GPU)
    ctx = await br.new_context(viewport={'width': 1280, 'height': 800}, device_scale_factor=1.25)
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
    await pg.add_style_tag(content='#teamPick{display:none!important}#cinemaSkip{display:none!important}')
    await asyncio.sleep(3)
    await ev("()=>{ document.getElementById('cinema').hidden = false; __t.endRestore(); }"); await asyncio.sleep(1.5)
    await pg.add_style_tag(content=CSS)
    cells = []
    for v, title, states in ROWS:
        row = []
        for st, cap in states:
            await ev(SET, [v, st, SVG]); await asyncio.sleep(.5)
            p = OUT / f'{v}_{st}.png'; await pg.screenshot(path=str(p)); row.append((cap, p))
        cells.append((title, row))
    print('errors:', errors, flush=True)
    await br.close(); await pw.stop()

    W, H, PAD, HEAD = 800, 500, 20, 60
    f1 = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 32); f2 = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 22)
    sheet = Image.new('RGB', (PAD + 3 * (W + PAD), PAD + len(cells) * (HEAD + H + 42 + PAD)), '#f4f6f8'); d = ImageDraw.Draw(sheet); y = PAD
    for title, row in cells:
        d.text((PAD, y + 8), title, font=f1, fill='#10202e'); y += HEAD
        for i, (cap, p) in enumerate(row):
            im = Image.open(p).convert('RGB').resize((W, H), Image.LANCZOS); x = PAD + i * (W + PAD); sheet.paste(im, (x, y)); d.text((x + 4, y + H + 6), cap, font=f2, fill='#34475a')
        y += H + 42 + PAD
    sheet.save(OUT / 'sheet.png'); print('sheet', sheet.size, flush=True)

asyncio.run(main())
