"""마지막 장면 순서 점검 (2026-12-08): 대사가 전부 끝난 뒤에 영상이 뜨고, 영상 전에는 페이지 안 환원 연출(흐름·보호막)이 돌지 않는다.
사용: python -X utf8 ch5_check_ending_order.py <그림 폴더>   (정적 서버 8131 필요)"""
import asyncio, pathlib, subprocess, sys, time
from playwright.async_api import async_playwright

busy = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq chrome-headless-shell.exe', '/NH'], capture_output=True).stdout.count(b'chrome-headless-shell')
if busy and '--force' not in sys.argv: sys.exit(f'chrome-headless-shell {busy} running')
OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
REPO = pathlib.Path(__file__).resolve().parents[2]
HOOK = "const tutWorld = goWorld;"
SNAP = """()=>{ const vn = document.getElementById('vn'), lab = document.getElementById('labRoom'), b = document.getElementById('lrLaunch'), c = document.getElementById('cinema'), sf = window.__shieldFx && __shieldFx(), rf = window.__restoreFx && __restoreFx(), snd = document.getElementById('sndBtn');
  return {line:vn.dataset.on ? (document.getElementById('vnName').textContent + ': ' + __t.vn.full) : '', typing:!!vn.dataset.typing, lab:!!(lab && lab.dataset.on), btn:!!(b && b.dataset.on), cinema:!c.hidden, end:!document.getElementById('cinemaEnd').hidden,
    shield:!!(sf && sf.on), flow:rf ? rf.phase : '', glyph:lab ? lab.querySelectorAll('#lrMap .flow').length : 0, snd:snd ? getComputedStyle(snd).display : 'none'}; }"""


async def main():
    pw = await async_playwright().start(); br = await pw.chromium.launch(args=["--use-gl=angle", "--use-angle=d3d11", "--ignore-gpu-blocklist"])
    src = (REPO / 'chapter05/index.html').read_text(encoding='utf-8').replace(HOOK, HOOK + " window.__t = new Proxy({}, {get:(_, k)=> eval(String(k))});")
    ctx = await br.new_context(viewport={'width': 1280, 'height': 800})
    await ctx.add_init_script("localStorage.setItem('void-reset','9999999999999');")
    await ctx.route('**/api/void/**', lambda r: r.abort())
    await ctx.route('**/chapter05/index.html*', lambda rt: rt.fulfill(status=200, content_type='text/html; charset=utf-8', body=src))
    pg = await ctx.new_page(); errors = []; pg.on('pageerror', lambda e: errors.append(str(e)[:300]))
    await pg.goto('http://127.0.0.1:8131/chapter05/index.html?team=12', wait_until='load', timeout=120000)
    for _ in range(240):
        if await pg.evaluate('!!(window.__dbg&&window.__dbg.setWorld&&window.__t)'): break
        await asyncio.sleep(.5)
    await pg.evaluate("__dbg.tutEnd&&__dbg.tutEnd()"); await pg.add_style_tag(content='#teamPick{display:none!important}'); await asyncio.sleep(3)
    # 모든 구역이 복구된 것으로 보이게 해 연구실 평면도에 문양 전체가 켜지는지 본다
    await pg.evaluate("()=>{ __t.MI.forEach(m=>{ try{ __t.DEMO.add(m.id); }catch(_){} }); window.__rs = 0; __t.restoreShow().then(()=>{ window.__rs = 1; }); }")
    log = []; last = None; t0 = time.time(); shots = set(); bad = []
    while time.time() - t0 < 240:
        s = await pg.evaluate(SNAP)
        if s['shield'] or s['flow'] in ('flow', 'spread'): bad.append(('in-page fx', s['flow'], s['shield']))
        key = (s['line'], s['lab'], s['btn'], s['cinema'])
        if key != last:
            last = key; log.append(s); print(f"{time.time()-t0:5.1f}s", {k: v for k, v in s.items() if v}, flush=True)
            if s['lab'] and s['line'] and 'lab_line' not in shots: shots.add('lab_line'); await asyncio.sleep(1.2); await pg.screenshot(path=str(OUT / 'ending_lab_line.jpg'), type='jpeg', quality=85)
        if s['cinema']: break
        if s['btn'] and not s['line']: await pg.click('#lrLaunch', force=True)
        elif s['line']: await pg.keyboard.press('Space')
        await asyncio.sleep(.45)
    await asyncio.sleep(1.5); fin = await pg.evaluate(SNAP); await pg.screenshot(path=str(OUT / 'ending_cinema.jpg'), type='jpeg', quality=85)
    lines = [s['line'] for s in log if s['line']]; cin = [i for i, s in enumerate(log) if s['cinema']]
    flow_lines_in_lab = [s for s in log if '일루아가 제자리로 흐르고' in s['line']]
    ok = (fin['cinema'] and not bad and not errors and any('허락하마' in l for l in lines) and any('문양' in l for l in lines) and any('네이티' in l for l in lines)
          and all(not s['line'] for s in log[cin[0]:]) and flow_lines_in_lab and flow_lines_in_lab[0]['lab'] and fin['snd'] == 'none')
    print('OK' if ok else 'FAIL', 'lines', len(lines), 'bad', bad[:3], 'errors', errors, 'snd during film', fin['snd'], 'glyph on lab map', flow_lines_in_lab[0]['glyph'] if flow_lines_in_lab else None, flush=True)
    await br.close(); await pw.stop()

asyncio.run(main())
