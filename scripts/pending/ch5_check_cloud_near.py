"""구름이 화면을 가리지 않는지: 카메라를 구름 바로 옆에 두면 구름 크기가 0, 멀면 1.
사용: python -X utf8 ch5_check_cloud_near.py   (정적 서버 8131 필요)"""
import asyncio, pathlib, subprocess, sys
from playwright.async_api import async_playwright

busy = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq chrome-headless-shell.exe', '/NH'], capture_output=True).stdout.count(b'chrome-headless-shell')
if busy and '--force' not in sys.argv: sys.exit(f'chrome-headless-shell {busy} running')
REPO = pathlib.Path(__file__).resolve().parents[2]
HOOK = "const tutWorld = goWorld;"
JS = """()=>{ const T = __t, cam = T.camera, keep = cam.position.clone(), out = [], run = ()=> T.islAnim.forEach(f=>{ try{ f(performance.now()/1000); }catch(_){} });
  T.clouds.forEach(c=>{ cam.position.copy(c.g.position).add(new T.THREE.Vector3(c.s*1.5, 0, 0)); run(); const near = c.g.scale.x; cam.position.copy(c.g.position).add(new T.THREE.Vector3(c.s*9, 0, 0)); run(); out.push([near, c.g.scale.x]); });
  cam.position.copy(keep); run(); return out; }"""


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
    await asyncio.sleep(3); r = await pg.evaluate(JS)
    ok = len(r) >= 17 and all(a == 0 and b == 1 for a, b in r) and not errors
    print('OK' if ok else 'FAIL', len(r), r[:3], 'errors', errors, flush=True)
    await br.close(); await pw.stop()

asyncio.run(main())
