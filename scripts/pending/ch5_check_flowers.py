"""꽃 무리·토피어리 화분·정전 중 드론 점검. 꽃이 땅에서 줄기로 이어지는지 가까이서 찍고 숫자로 본다.
사용: python -X utf8 ch5_check_flowers.py <그림 폴더>   (정적 서버 8131 필요)"""
import asyncio, pathlib, subprocess, sys
from playwright.async_api import async_playwright

busy = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq chrome-headless-shell.exe', '/NH'], capture_output=True).stdout.count(b'chrome-headless-shell')
if busy and '--force' not in sys.argv: sys.exit(f'chrome-headless-shell {busy} running')
OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
REPO = pathlib.Path(__file__).resolve().parents[2]
GPU = ["--use-gl=angle", "--use-angle=d3d11", "--ignore-gpu-blocklist"]
HOOK = "const tutWorld = goWorld;"
STAT = """()=>{ const T = __t, fc = T.islRoot.userData.flowerClusters, m = new T.THREE.Matrix4(), G = 4; let live = 0, bad = 0, orphan = 0, first = null;
  const [stems, cen, more] = fc.extra.map(e=> e[0]);
  for(let i = 0; i < fc.mesh.count; i++){ fc.mesh.getMatrixAt(i, m); const on = !!m.elements[0];
    for(let j = 0; j < 2; j++){ stems.getMatrixAt(i*2+j, m); const e = m.elements, s = !!e[0];
      if(s && !on) orphan++;
      if(s){ const bottom = e[13];   /* CYL()은 밑면이 원점이다. 2026-12-08에는 가운데로 잘못 계산해 떠 있는 줄기를 통과시켰다 */ if(Math.abs(bottom - G) > 0.05) bad++; } }
    if(on){ live++; if(!first && i > 200) first = [fc.spots[i][0], fc.spots[i][1]]; } }
  const drones = T.sceneI.children.filter(o=> o.isGroup && o.children.length === 11 && T.SIM_DIM.includes(o)); T.islAnim.forEach(f=>{ try{ f(performance.now()/1000); }catch(_){} });
  return {live, bad, orphan, first, power:T.parkPowerOn(), droneScale:drones.map(d=> d.scale.x)}; }"""
SHOT = """([x, z, dx, dz, h])=>{ const T = __t, c = new T.THREE.PerspectiveCamera(50, innerWidth/innerHeight, .1, 3000); c.position.set(x + dx, 4 + h, z + dz); c.lookAt(x, 4.8, z);
  const L = new T.THREE.HemisphereLight(0xffffff, 0x8899aa, 1.6); T.sceneI.add(L); T.renderer.render(T.sceneI, c); T.sceneI.remove(L); return T.renderer.domElement.toDataURL('image/jpeg', .9); }"""


async def main():
    import base64
    pw = await async_playwright().start(); br = await pw.chromium.launch(args=GPU)
    src = (REPO / 'chapter05/index.html').read_text(encoding='utf-8').replace("add(islRoot, CYL(1.55, 1.15, 1.4, 12)", "(window.__pots = window.__pots || []).push([x+ox, z+oz]); add(islRoot, CYL(1.55, 1.15, 1.4, 12)").replace(HOOK, HOOK + " window.__t = new Proxy({}, {get:(_, k)=> eval(String(k))});")
    ctx = await br.new_context(viewport={'width': 1280, 'height': 800})
    await ctx.add_init_script("localStorage.setItem('void-reset','9999999999999');")
    await ctx.route('**/api/void/**', lambda r: r.abort())
    await ctx.route('**/chapter05/index.html*', lambda rt: rt.fulfill(status=200, content_type='text/html; charset=utf-8', body=src))
    pg = await ctx.new_page(); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)[:300]))
    await pg.goto('http://127.0.0.1:8131/chapter05/index.html?team=12', wait_until='load', timeout=120000)
    for _ in range(240):
        if await pg.evaluate('!!(window.__dbg&&window.__dbg.setWorld&&window.__t)'): break
        await asyncio.sleep(.5)
    await pg.evaluate("__dbg.tutEnd&&__dbg.tutEnd()"); await asyncio.sleep(4)
    st = await pg.evaluate(STAT); print(st, flush=True)
    x, z = st['first']
    for name, a in (('flower_near', [x, z, 7, 7, 1.7]), ('flower_low', [x, z, 4, -3, .8])):
        d = await pg.evaluate(SHOT, a); (OUT / f'{name}.jpg').write_bytes(base64.b64decode(d.split(',')[1]))
    pot = await pg.evaluate("""()=> (window.__pots || [])[0] || null""")
    print('pot', pot, flush=True)
    if pot:
        d = await pg.evaluate(SHOT, [pot[0] + 3, pot[1], 2, 13, 2.2]); (OUT / 'topiary.jpg').write_bytes(base64.b64decode(d.split(',')[1]))
    ok = st['bad'] == 0 and st['orphan'] == 0 and st['live'] > 100 and (st['power'] or all(v == 0 for v in st['droneScale'])) and len(st['droneScale']) == 4 and not errors
    print('OK' if ok else 'FAIL', 'errors', errors, flush=True)
    await br.close(); await pw.stop()

asyncio.run(main())
