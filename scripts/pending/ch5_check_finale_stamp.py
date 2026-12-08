"""마지막 카드(SCAN BREAK COMPLETE 도장) 점검: 영상이 끝난 것처럼 endRestore를 불러 도장 연출의 시점별 그림과 최종 배치를 본다.
사용: python -X utf8 ch5_check_finale_stamp.py <그림 폴더>   (정적 서버 8131 필요)"""
import asyncio, pathlib, subprocess, sys
from playwright.async_api import async_playwright

busy = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq chrome-headless-shell.exe', '/NH'], capture_output=True).stdout.count(b'chrome-headless-shell')
if busy and '--force' not in sys.argv: sys.exit(f'chrome-headless-shell {busy} running')
OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
REPO = pathlib.Path(__file__).resolve().parents[2]
URL = 'http://127.0.0.1:8131/chapter05/index.html?team=12'
GPU = ["--use-gl=angle", "--use-angle=d3d11", "--ignore-gpu-blocklist"]
HOOK = "const tutWorld = goWorld;"
RENDERER = "(()=>{ const g = document.createElement('canvas').getContext('webgl'); const e = g && g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'none'; })()"
BOX = """(()=>{ const r = s=>{ const e = document.querySelector(s); if(!e) return null; const b = e.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top), Math.round(b.right), Math.round(b.bottom)]; };
  const e = document.getElementById('cinemaEnd'); return {vw:innerWidth, vh:innerHeight, hidden:e.hidden, go:e.classList.contains('go'), stamp:r('#cinemaEnd .stamp'), h1:r('#cinemaEnd h1'), btn:r('#cinemaX'), snd:r('#sndBtn'),
    h1Text:e.querySelector('h1').textContent, bg:getComputedStyle(e.querySelector('.bg')).backgroundImage.slice(0, 60), epi:!!e.querySelector('.epi'), log:(window.__t.SND.log || []).slice(-3)}; })()"""
VIEWS = [('desk', 1280, 800), ('tabL', 1280, 690), ('tabP', 800, 1170), ('phone', 667, 375)]


async def main():
    pw = await async_playwright().start(); br = await pw.chromium.launch(args=GPU)
    src = (REPO / 'chapter05/index.html').read_text(encoding='utf-8')
    src = src.replace(HOOK, HOOK + " window.__t = new Proxy({}, {get:(_, k)=> eval(String(k))});")
    fails = []
    for name, w, h in VIEWS:
        ctx = await br.new_context(viewport={'width': w, 'height': h})
        await ctx.add_init_script("localStorage.setItem('void-reset','9999999999999');")
        await ctx.route('**/api/void/**', lambda r: r.abort())
        await ctx.route('**/chapter05/index.html*', lambda rt: rt.fulfill(status=200, content_type='text/html; charset=utf-8', body=src))
        pg = await ctx.new_page(); errors = []; bad = []
        pg.on('pageerror', lambda e: errors.append(str(e)[:300]))
        pg.on('response', lambda r: bad.append(r.url[-40:]) if r.status >= 400 and 'restore_end' in r.url else None)
        await pg.goto(URL, wait_until='load', timeout=120000)
        for _ in range(240):
            if await pg.evaluate('!!(window.__dbg&&window.__dbg.setWorld&&window.__t)'): break
            await asyncio.sleep(.5)
        ev = pg.evaluate
        if name == 'desk': print('renderer:', await ev(RENDERER), flush=True)
        await ev("__dbg.tutEnd&&__dbg.tutEnd()")
        await pg.add_style_tag(content='#teamPick{display:none!important}')
        await asyncio.sleep(3)
        await pg.mouse.click(5, 5); await asyncio.sleep(.5)            # 첫 터치: 소리 풀림
        await ev("()=>{ __t.SND.log = []; document.getElementById('cinema').hidden = false; __t.endRestore(); }")
        if name == 'desk':
            # 연출을 원하는 시점에 세워 찍는다(실시간으로는 0.3초짜리 움직임을 못 잡는다)
            for t in (300, 620, 700, 760, 900, 1500, 2400):
                await ev("t=>{ document.getElementById('cinemaEnd').getAnimations({subtree:true}).forEach(a=>{ a.pause(); a.currentTime = t; }); }", t)
                await asyncio.sleep(.15); await pg.screenshot(path=str(OUT / f'desk_t{t:04d}.jpg'), type='jpeg', quality=85)
            await ev("()=>{ document.getElementById('cinemaEnd').getAnimations({subtree:true}).forEach(a=> a.finish()); }")
        await asyncio.sleep(2.6)
        b = await ev(BOX); await pg.screenshot(path=str(OUT / f'{name}_final.jpg'), type='jpeg', quality=85)
        ok = (not b['hidden'] and b['go'] and not b['epi'] and b['h1Text'] == '일루아 환원 작전 성공' and 'restore_end' in b['bg'] and not bad
              and b['stamp'][0] >= 0 and b['stamp'][2] <= b['vw'] and b['stamp'][1] >= 0 and b['btn'][3] <= b['vh'] and b['h1'][1] >= b['stamp'][3] - 60 and b['btn'][1] >= b['h1'][3]
              and not (b['snd'] and b['btn'][2] > b['snd'][0] and b['btn'][3] > b['snd'][1] and b['btn'][0] < b['snd'][2] and b['btn'][1] < b['snd'][3]))
        if name == 'desk' and 'stamp' not in b['log']: ok = False
        print('OK  ' if ok else 'FAIL', name, b, 'errors', errors, 'bad', bad, flush=True)
        if not ok or errors: fails.append(name)
        # 「처음 화면으로」: 카드가 닫히고, 다시 열면 연출이 다시 나온다
        if name == 'desk':
            await pg.click('#cinemaX'); await asyncio.sleep(1); h = await ev("document.getElementById('cinema').hidden")
            print('OK  ' if h else 'FAIL', '처음 화면으로 누르면 닫힘', h, flush=True)
            if not h: fails.append('close')
        await ctx.close()
    print('FAILS', fails, flush=True)
    await br.close(); await pw.stop()

asyncio.run(main())
