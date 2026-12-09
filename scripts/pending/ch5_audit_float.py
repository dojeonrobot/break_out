"""섬 전체에서 땅·다른 물체에 닿지 않고 떠 있는 물체를 찾는다(배치 전 상태 ?nobatch=1, 전원 켜진 섬).
행렬 계산이 아니라 실제 꼭짓점의 가장 낮은 점에서 아래로 쏜 선과 지형 높이 지도로 잰다.
사용: python -X utf8 ch5_audit_float.py <결과 폴더> [--force]"""
import asyncio, base64, json, pathlib, subprocess, sys, time
from playwright.async_api import async_playwright
from PIL import Image, ImageDraw, ImageFont

busy = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq chrome-headless-shell.exe', '/NH'], capture_output=True).stdout.count(b'chrome-headless-shell')
if busy and '--force' not in sys.argv: sys.exit(f'chrome-headless-shell {busy} running')
OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
REPO = pathlib.Path(__file__).resolve().parents[2]; PORT = 8141
GPU = ["--use-gl=angle", "--use-angle=d3d11", "--ignore-gpu-blocklist"]
HOOK = "const tutWorld = goWorld;"
REN = """() => { const g = document.createElement('canvas').getContext('webgl'); if(!g) return 'no-webgl'; const e = g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'no-ext'; }"""
AUDIT = (pathlib.Path(__file__).parent / 'ch5_audit_float.js').read_text(encoding='utf-8')
SHOT = """([x, y, z, s, k])=>{ const T = __t, c = new T.THREE.PerspectiveCamera(48, 4/3, .1, 4000); const a = k ? 2.4 : .7; c.position.set(x + Math.cos(a)*s*2.3, y + s*.3 + .5, z + Math.sin(a)*s*2.3); c.lookAt(x, y, z);
  const L = new T.THREE.HemisphereLight(0xffffff, 0x8899aa, .05); T.sceneI.add(L); const r = T.renderer, sz = new T.THREE.Vector2(); r.getSize(sz); c.aspect = sz.x/sz.y; c.updateProjectionMatrix(); r.render(T.sceneI, c); T.sceneI.remove(L); return r.domElement.toDataURL('image/jpeg', .85); }"""


async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=str(REPO), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5)
    try:
        pw = await async_playwright().start(); br = await pw.chromium.launch(args=GPU)
        src = (REPO / 'chapter05/index.html').read_text(encoding='utf-8').replace(HOOK, HOOK + " window.__t = new Proxy({}, {get:(_, k)=> eval(String(k))});")
        ctx = await br.new_context(viewport={'width': 960, 'height': 720})
        await ctx.add_init_script("localStorage.setItem('void-sound','0');")
        await ctx.route('**/api/void/**', lambda r: r.abort())
        await ctx.route('**/chapter05/index.html*', lambda rt: rt.fulfill(status=200, content_type='text/html; charset=utf-8', body=src))
        pg = await ctx.new_page(); errors = []
        pg.on('pageerror', lambda e: errors.append(str(e)[:300]))
        await pg.goto(f'http://127.0.0.1:{PORT}/chapter05/index.html?world=island&nobatch=1', wait_until='domcontentloaded', timeout=120000)
        print('renderer:', await pg.evaluate(REN), flush=True)
        for _ in range(480):
            try:
                if await pg.evaluate("typeof window.__dbg!=='undefined' && !!window.__dbg.rideState && !!window.__t"): break
            except Exception: pass
            await asyncio.sleep(.25)
        await asyncio.sleep(8)
        res = await pg.evaluate(AUDIT)
        (OUT / 'float.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
        print('power', res.get('power'), 'items', res['nItems'], 'bigs', len(res['bigs']), 'floating clusters', len(res['clusters']), 'tier2 groups', len(res['tier2']), 'sec', res['sec'], flush=True)
        try: ft = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 20)
        except Exception: ft = ImageFont.load_default()
        seen = {}; targets = []
        for i, c in enumerate(res['clusters']):
            if c['gap'] > 1e8: continue
            k = (c['label'][:60], c['color']); seen[k] = seen.get(k, 0) + 1
            if seen[k] <= 2: targets.append(('F%d' % i, c['c'], c['size'], c['label'][:26], c['gap']))
        seen = {}
        for i, t in enumerate(res['tier2']):
            k = t['label'][:60]; seen[k] = seen.get(k, 0) + 1
            if seen[k] <= 1 and len(targets) < 190: targets.append(('T%d' % i, t['ex'], t['size'], t['label'][:26], t['gap']))
        tiles = []
        for name, c, size, label, gap in targets:
            s = max(3.5, min(size, 60))
            d = await pg.evaluate(SHOT, [c[0], c[1], c[2], s, 0])
            f = OUT / f'{name}.jpg'; f.write_bytes(base64.b64decode(d.split(',')[1]))
            im = Image.open(f).convert('RGB').resize((640, 480)); dr = ImageDraw.Draw(im); dr.rectangle([0, 0, 640, 28], fill=(0, 0, 0)); dr.text((6, 2), f'{name} {label} 틈{gap}', fill=(255, 255, 0), font=ft); tiles.append(im)
        for s in range(0, len(tiles), 9):
            sheet = Image.new('RGB', (1920, 1440), (255, 255, 255))
            for j, im in enumerate(tiles[s:s+9]): sheet.paste(im, ((j % 3)*640, (j//3)*480))
            sheet.save(OUT / f'sheet_{s//9:02d}.jpg', quality=85)
        print('sheets', (len(tiles) + 8)//9, 'errors', errors[:3], flush=True)
        await br.close(); await pw.stop()
    finally:
        srv.terminate()

asyncio.run(main())
