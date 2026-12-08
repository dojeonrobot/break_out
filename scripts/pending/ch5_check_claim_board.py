"""동굴 재판의 증언판 점검 (2026-12-08): 누를 때마다 증언이 하나씩 쌓이고, 셋 다 나온 뒤 한 번 더 누르면 닫힌다. 횃불 표시와 겹치지 않는다.
사용: python -X utf8 ch5_check_claim_board.py <그림 폴더>   (정적 서버 8131 필요)"""
import asyncio, pathlib, subprocess, sys
from playwright.async_api import async_playwright

busy = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq chrome-headless-shell.exe', '/NH'], capture_output=True).stdout.count(b'chrome-headless-shell')
if busy and '--force' not in sys.argv: sys.exit(f'chrome-headless-shell {busy} running')
OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
REPO = pathlib.Path(__file__).resolve().parents[2]
HOOK = "const tutWorld = goWorld;"
BOX = """()=>{ const r = s=>{ const e = document.querySelector(s); if(!e) return null; const b = e.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top), Math.round(b.right), Math.round(b.bottom)]; };
  return {vw:innerWidth, vh:innerHeight, torch:r('#torchHud'), hd:r('#claimBoard .hd'), last:r('#claimBoard .row:last-of-type'), ft:r('#claimBoard .ft'), rows:[...document.querySelectorAll('#claimBoard .row')].map(e=> Math.round(e.getBoundingClientRect().height))}; }"""


async def main():
    pw = await async_playwright().start(); br = await pw.chromium.launch(args=["--use-gl=angle", "--use-angle=d3d11", "--ignore-gpu-blocklist"]); fails = []
    src = (REPO / 'chapter05/index.html').read_text(encoding='utf-8').replace(HOOK, HOOK + " window.__t = new Proxy({}, {get:(_, k)=> eval(String(k))});")
    for tag, w, h, touch in (('desk', 1280, 800, False), ('tabL', 1280, 690, True), ('tabP', 800, 1170, True), ('phone', 667, 375, True)):
        ctx = await br.new_context(viewport={'width': w, 'height': h}, has_touch=touch)
        await ctx.add_init_script("localStorage.setItem('void-reset','9999999999999');")
        await ctx.route('**/api/void/**', lambda r: r.abort())
        await ctx.route('**/chapter05/index.html*', lambda rt: rt.fulfill(status=200, content_type='text/html; charset=utf-8', body=src))
        pg = await ctx.new_page(); errors = []; pg.on('pageerror', lambda e: errors.append(str(e)[:300]))
        await pg.goto('http://127.0.0.1:8131/chapter05/index.html?team=12', wait_until='load', timeout=120000)
        for _ in range(240):
            if await pg.evaluate('!!(window.__dbg&&window.__dbg.setWorld&&window.__t)'): break
            await asyncio.sleep(.5)
        await pg.evaluate("__dbg.tutEnd&&__dbg.tutEnd()"); await pg.add_style_tag(content='#teamPick{display:none!important}'); await asyncio.sleep(2.5)
        await pg.evaluate("()=>{ window.__cb = 0; __t.torchHud(3); __t.claimBoard(__t.CAVE_TRIAL[1].claim).then(()=>{ window.__cb = 1; }); }")
        seen = []
        for i in range(3):
            await asyncio.sleep(.6); seen.append((await pg.evaluate("__claim()"))['shown'])
            if i < 2:
                if touch: await pg.mouse.click(w // 2, h - 20)
                else: await pg.keyboard.press('Space')
        b = await pg.evaluate(BOX); await pg.screenshot(path=str(OUT / f'claim_{tag}.jpg'), type='jpeg', quality=85)
        open_before = await pg.evaluate("window.__cb")
        await pg.click('#cbNext'); await asyncio.sleep(.4); closed = await pg.evaluate("[window.__cb, __claim()]")
        ok = seen == [1, 2, 3] and open_before == 0 and closed == [1, None] and b['hd'][1] >= b['torch'][3] and b['ft'][3] <= b['vh'] and not errors
        print('OK  ' if ok else 'FAIL', tag, seen, closed, b, errors, flush=True)
        if not ok: fails.append(tag)
        await ctx.close()
    print('FAILS', fails, flush=True)
    await br.close(); await pw.stop()

asyncio.run(main())
