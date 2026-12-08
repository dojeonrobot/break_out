"""2026-12-08 묶음 점검: 기계실 문 뒤 통로(사다리 없음), 순서대로 누르기 한 줄, 연구실 평면도에 기록 없는 구역의 흐름 없음, 태블릿의 「탐지」 안내.
사용: python -X utf8 ch5_check_1208_misc.py <그림 폴더>   (정적 서버 8131 필요)"""
import asyncio, base64, pathlib, subprocess, sys
from playwright.async_api import async_playwright

busy = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq chrome-headless-shell.exe', '/NH'], capture_output=True).stdout.count(b'chrome-headless-shell')
if busy and '--force' not in sys.argv: sys.exit(f'chrome-headless-shell {busy} running')
OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
REPO = pathlib.Path(__file__).resolve().parents[2]
GPU = ["--use-gl=angle", "--use-angle=d3d11", "--ignore-gpu-blocklist"]
HOOK = "const tutWorld = goWorld;"
DOOR = """(name)=>{ const T = __t, R = T.labSet(), k = R.k, V = {near:[[4, 3.6, 11.5], [1.6, 2.8, 0]], in:[[2.5, 2.5, 5.6], [2.4, 2.3, -1]], side:[[6.5, 3.2, 7], [2.4, 2.2, -3]]}[name];
  R.open = 1; R.pose(); const c = new T.THREE.PerspectiveCamera(50, innerWidth/innerHeight, .05, 3000); c.position.set(V[0][0]*k, V[0][1]*k, V[0][2]*k); c.lookAt(V[1][0]*k, V[1][1]*k, V[1][2]*k);
  T.renderer.render(R.scene, c); return T.renderer.domElement.toDataURL('image/jpeg', .9); }"""
SEQ = """(n)=>{ const el = __t.remPlayEl(); el.hidden = false; document.getElementById('rpT').textContent = '순서대로 누르기';
  document.getElementById('rpBody').innerHTML = '<div class="seq">' + Array.from({length:n}, (_, j)=> '<i class="' + (j < 3 ? 'ok' : j === 3 ? 'now' : '') + '">→</i>').join('') + '</div><div class="tm"><b></b></div>';
  const r = [...el.querySelectorAll('.seq i')].map(i=> i.getBoundingClientRect()), b = el.getBoundingClientRect();
  return {rows:new Set(r.map(x=> Math.round(x.top))).size, w:Math.round(r[0].width), h:Math.round(r[0].height), inside:r.every(x=> x.left >= b.left && x.right <= b.right)}; }"""
LAB = """()=>{ const T = __t, R = T.labRoom(); R.draw(); const m = document.getElementById('lrMap'); return {ghost:m.querySelectorAll('.ghost').length, flow:m.querySelectorAll('.flow').length, on:R.on.length}; }"""


async def boot(br, w, h, touch, src):
    ctx = await br.new_context(viewport={'width': w, 'height': h}, has_touch=touch, is_mobile=touch)
    await ctx.add_init_script("localStorage.setItem('void-reset','9999999999999');")
    await ctx.route('**/api/void/**', lambda r: r.abort())
    await ctx.route('**/chapter05/index.html*', lambda rt: rt.fulfill(status=200, content_type='text/html; charset=utf-8', body=src))
    pg = await ctx.new_page(); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)[:300]))
    await pg.goto('http://127.0.0.1:8131/chapter05/index.html?team=12', wait_until='load', timeout=120000)
    for _ in range(240):
        if await pg.evaluate('!!(window.__dbg&&window.__dbg.setWorld&&window.__t)'): break
        await asyncio.sleep(.5)
    await pg.evaluate("__dbg.tutEnd&&__dbg.tutEnd()"); await pg.add_style_tag(content='#teamPick{display:none!important}'); await asyncio.sleep(3)
    return ctx, pg, errors


async def main():
    pw = await async_playwright().start(); br = await pw.chromium.launch(args=GPU); fails = []
    src = (REPO / 'chapter05/index.html').read_text(encoding='utf-8').replace(HOOK, HOOK + " window.__t = new Proxy({}, {get:(_, k)=> eval(String(k))});")
    ctx, pg, errors = await boot(br, 1280, 800, False, src)
    for name in ('near', 'in', 'side'):
        d = await pg.evaluate(DOOR, name); (OUT / f'door_{name}.jpg').write_bytes(base64.b64decode(d.split(',')[1]))
    lab = await pg.evaluate(LAB); print('lab map', lab, flush=True)
    if lab['ghost']: fails.append('ghost')
    for n in (6, 9, 11):
        r = await pg.evaluate(SEQ, n); print('seq desk', n, r, flush=True)
        if r['rows'] != 1 or not r['inside']: fails.append(f'seq{n}')
    await pg.screenshot(path=str(OUT / 'seq_desk.jpg'), type='jpeg', quality=85)
    line = await pg.evaluate("[__t.COARSE, __t.STEP_LINE.rail, __t.STORY.remRail[1].text]"); print('desk', line, flush=True)
    if '손가락' in line[1]: fails.append('desk line')
    # 동굴 재판: 증언 표시와 횃불(목숨)
    await pg.evaluate("()=>{ __t.remPlayEl().hidden = true; __t.torchHud(3); __t.say([{who:'코덱스', claim:true, text:'② 우리 선대는 쓰러진 그들을 거두어 주었다.'}, {who:'제로', text:'다음 줄'}]); }")
    await asyncio.sleep(1.6); c1 = await pg.evaluate("[!!document.getElementById('vn').dataset.claim, __torch()]"); await pg.screenshot(path=str(OUT / 'cave_claim.jpg'), type='jpeg', quality=85)
    await pg.evaluate("()=>{ __t.vnNext(); __t.vnNext(); }"); await asyncio.sleep(.3); c2 = await pg.evaluate("!!document.getElementById('vn').dataset.claim")
    await pg.evaluate("__t.torchHud(2, true)"); await asyncio.sleep(1.9); await pg.screenshot(path=str(OUT / 'cave_torch_hit.jpg'), type='jpeg', quality=85)
    await asyncio.sleep(1.6); t2 = await pg.evaluate("__torch()"); await pg.evaluate("__t.torchHud(-1)"); t3 = await pg.evaluate("__torch()")
    print('cave', c1, c2, t2, t3, flush=True)
    if not c1[0] or c2 or c1[1]['lit'] != 3 or t2['lit'] != 2 or t3 is not None: fails.append('cave')
    if errors: fails.append('errors'); print(errors)
    await ctx.close()
    for tag, w, h in (('tabL', 1280, 690), ('tabP', 800, 1170)):
        ctx, pg, errors = await boot(br, w, h, True, src)
        for n in (9, 11):
            r = await pg.evaluate(SEQ, n); print('seq', tag, n, r, flush=True)
            if r['rows'] != 1 or not r['inside']: fails.append(f'{tag}seq{n}')
        await pg.screenshot(path=str(OUT / f'seq_{tag}.jpg'), type='jpeg', quality=85)
        line = await pg.evaluate("[__t.COARSE, __t.STEP_LINE.rail, __t.STORY.remRail[1].text]"); print(tag, line, flush=True)
        if not line[0] or '화면의 「탐지」 버튼' not in line[1] or '화면의 「탐지」 버튼' not in line[2]: fails.append(tag + ' line')
        if errors: fails.append('errors'); print(errors)
        await ctx.close()
    print('FAILS', fails, flush=True)
    await br.close(); await pw.stop()

asyncio.run(main())
