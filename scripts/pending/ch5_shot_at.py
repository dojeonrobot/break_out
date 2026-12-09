"""섬의 좌표 목록을 실제 배포와 같은 상태(배치됨, 전원 켜짐, 한낮)로 가까이서 찍어 모음 그림으로 만든다.
사용: python -X utf8 ch5_shot_at.py <결과 폴더> <목록 json> [--force]
목록: [[이름, x, y, z, 거리, 방위각(도), 높이 비율], ...]  카메라 = 중심 + (cos·거리, 거리·높이 비율, sin·거리)"""
import asyncio, base64, json, pathlib, subprocess, sys, time
from playwright.async_api import async_playwright
from PIL import Image, ImageDraw, ImageFont

busy = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq chrome-headless-shell.exe', '/NH'], capture_output=True).stdout.count(b'chrome-headless-shell')
if busy and '--force' not in sys.argv: sys.exit(f'chrome-headless-shell {busy} running')
OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True); SPOTS = json.load(open(sys.argv[2], encoding='utf-8'))
REPO = pathlib.Path(__file__).resolve().parents[2]; PORT = 8141
GPU = ["--use-gl=angle", "--use-angle=d3d11", "--ignore-gpu-blocklist"]
HOOK = "const tutWorld = goWorld;"
REN = """() => { const g = document.createElement('canvas').getContext('webgl'); if(!g) return 'no-webgl'; const e = g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'no-ext'; }"""
SHOT = """([x, y, z, d, a, e])=>{ const T = __t, r = T.renderer, sz = new T.THREE.Vector2(); r.getSize(sz); const c = new T.THREE.PerspectiveCamera(48, sz.x/sz.y, .1, 4000); a = a*Math.PI/180; c.position.set(x + Math.cos(a)*d, y + d*e, z + Math.sin(a)*d); c.lookAt(x, y, z);
  r.render(T.sceneI, c); return r.domElement.toDataURL('image/jpeg', .9); }"""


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
        await pg.goto(f'http://127.0.0.1:{PORT}/chapter05/index.html?world=island', wait_until='domcontentloaded', timeout=120000)
        print('renderer:', await pg.evaluate(REN), flush=True)
        for _ in range(480):
            try:
                if await pg.evaluate("typeof window.__dbg!=='undefined' && !!window.__dbg.rideState && !!window.__t"): break
            except Exception: pass
            await asyncio.sleep(.25)
        await asyncio.sleep(8)
        print('power', await pg.evaluate('__t.parkPowerOn()'), flush=True)
        try: ft = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 24)
        except Exception: ft = ImageFont.load_default()
        tiles = []
        for name, x, y, z, d, a, e in SPOTS:
            data = await pg.evaluate(SHOT, [x, y, z, d, a, e])
            f = OUT / f'{name}.jpg'; f.write_bytes(base64.b64decode(data.split(',')[1]))
            im = Image.open(f).convert('RGB').resize((960, 720)); dr = ImageDraw.Draw(im); dr.rectangle([0, 0, 960, 34], fill=(0, 0, 0)); dr.text((8, 2), name, fill=(255, 255, 0), font=ft); tiles.append(im)
        for s in range(0, len(tiles), 4):
            sheet = Image.new('RGB', (1920, 1440), (255, 255, 255))
            for j, im in enumerate(tiles[s:s+4]): sheet.paste(im, ((j % 2)*960, (j//2)*720))
            sheet.save(OUT / f'sheet_{s//4:02d}.jpg', quality=88)
        print('sheets', (len(tiles) + 3)//4, 'errors', errors[:3], flush=True)
        await br.close(); await pw.stop()
    finally:
        srv.terminate()

asyncio.run(main())
