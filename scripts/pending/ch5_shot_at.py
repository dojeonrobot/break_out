"""섬의 좌표 목록을 실제 배포와 같은 상태(배치됨, 전원 켜짐, 한낮)로 가까이서 찍어 모음 그림으로 만든다.
사용: python -X utf8 ch5_shot_at.py <결과 폴더> <목록 json> [--force]
목록: [[이름, x, y, z, 거리, 방위각(도), 높이 비율], ...]  카메라 = 중심 + (cos·거리, 거리·높이 비율, sin·거리)"""
import asyncio, base64, json, pathlib, subprocess, sys, time
from playwright.async_api import async_playwright
from PIL import Image, ImageDraw, ImageFont

busy = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq chrome-headless-shell.exe', '/NH'], capture_output=True).stdout.count(b'chrome-headless-shell')
if busy and '--force' not in sys.argv: sys.exit(f'chrome-headless-shell {busy} running')
OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True); SPOTS = [] if sys.argv[2] == 'ALL' else json.load(open(sys.argv[2], encoding='utf-8'))   # ALL: 시설(놀이기구·상점·명소) 전부를 앞뒤 두 방향에서
REPO = pathlib.Path(__file__).resolve().parents[2]; PORT = 8141
GPU = ["--use-gl=angle", "--use-angle=d3d11", "--ignore-gpu-blocklist"]
HOOK = "const tutWorld = goWorld;"
REN = """() => { const g = document.createElement('canvas').getContext('webgl'); if(!g) return 'no-webgl'; const e = g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'no-ext'; }"""
SHOT = """([x, y, z, d, a, e])=>{ const T = __t, r = T.renderer, sz = new T.THREE.Vector2(); r.getSize(sz); const c = new T.THREE.PerspectiveCamera(48, sz.x/sz.y, .1, 4000); a = a*Math.PI/180; c.position.set(x + Math.cos(a)*d, y + d*e, z + Math.sin(a)*d); c.lookAt(x, y, z);
  r.render(T.sceneI, c); return r.domElement.toDataURL('image/jpeg', .9); }"""

# 목록 항목이 [이름, "시설 이름", 방위각, 높이 비율, 거리 배수]이면 그 시설의 실제 상자를 재서 찍는다(좌표를 손으로 맞추면 빗나간다).
SHOTL = """([label, a, e, k])=>{ const T = __t, b = T.IB.find(b=> b.label === label); if(!b || !b.mesh) return null; const bx = new T.THREE.Box3().setFromObject(b.mesh), c = bx.getCenter(new T.THREE.Vector3()), s = bx.getSize(new T.THREE.Vector3());
  const d = Math.max(s.x, s.z, s.y*1.3, 12)*k, r = T.renderer, sz = new T.THREE.Vector2(); r.getSize(sz); const cam = new T.THREE.PerspectiveCamera(48, sz.x/sz.y, .1, 4000); a = a*Math.PI/180; cam.position.set(c.x + Math.cos(a)*d, bx.min.y + d*e, c.z + Math.sin(a)*d); cam.lookAt(c.x, bx.min.y + Math.min(s.y, d)*.4, c.z);
  r.render(T.sceneI, cam); return r.domElement.toDataURL('image/jpeg', .9); }"""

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
        spots = SPOTS
        if sys.argv[2] == 'ALL':
            labels = await pg.evaluate("[...new Set(__t.IB.filter(b=> b.mesh && ['ride','shop','place'].includes(b.c)).map(b=> b.label))]")
            spots = [[f'{i+1:02d}{"ab"[j]} {l}', l, ang, .5, 1.25] for i, l in enumerate(labels) for j, ang in enumerate((60, 240))]
        for sp in spots:
            name = sp[0].replace('/', ' ').replace(':', ' ').replace('·', ' ')
            data = await pg.evaluate(SHOTL, sp[1:]) if isinstance(sp[1], str) else await pg.evaluate(SHOT, sp[1:])
            if not data: print('skip', name, flush=True); continue
            f = OUT / f'{name}.jpg'; f.write_bytes(base64.b64decode(data.split(',')[1]))
            im = Image.open(f).convert('RGB').resize((960, 720)); dr = ImageDraw.Draw(im); dr.rectangle([0, 0, 960, 34], fill=(0, 0, 0)); dr.text((8, 2), name, fill=(255, 255, 0), font=ft); tiles.append(im)
        n = 3 if '--grid9' in sys.argv else 2; w, h = 1920//n, 1440//n   # --grid9: 한 장에 아홉 칸(훑어보기용)
        for s in range(0, len(tiles), n*n):
            sheet = Image.new('RGB', (1920, 1440), (255, 255, 255))
            for j, im in enumerate(tiles[s:s+n*n]): sheet.paste(im.resize((w, h)), ((j % n)*w, (j//n)*h))
            sheet.save(OUT / f'sheet_{s//(n*n):02d}.jpg', quality=88)
        print('sheets', (len(tiles) + 3)//4, 'errors', errors[:3], flush=True)
        await br.close(); await pw.stop()
    finally:
        srv.terminate()

asyncio.run(main())
