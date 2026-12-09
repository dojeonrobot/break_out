"""섬에서 (1) 다른 물체 속에 박힌 물체, (2) 한쪽에서만 보이는 서 있는 판을 찾는다(?nobatch=1, 전원 켜진 섬).
물체 안쪽 판정은 가운데와 여섯 방향 표본점에서 위로 쏜 선이 상대 물체의 면을 홀수 번 지나는지로 한다.
사용: python -X utf8 ch5_audit_overlap.py <결과 폴더> [--force]"""
import asyncio, json, pathlib, subprocess, sys, time
from playwright.async_api import async_playwright

busy = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq chrome-headless-shell.exe', '/NH'], capture_output=True).stdout.count(b'chrome-headless-shell')
if busy and '--force' not in sys.argv: sys.exit(f'chrome-headless-shell {busy} running')
OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
REPO = pathlib.Path(__file__).resolve().parents[2]; PORT = 8143
GPU = ["--use-gl=angle", "--use-angle=d3d11", "--ignore-gpu-blocklist"]
HOOK = "const tutWorld = goWorld;"
REN = """() => { const g = document.createElement('canvas').getContext('webgl'); if(!g) return 'no-webgl'; const e = g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'no-ext'; }"""
AUDIT = (pathlib.Path(__file__).parent / 'ch5_audit_overlap.js').read_text(encoding='utf-8')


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
        (OUT / 'overlap.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
        with open(OUT / 'overlap.txt', 'w', encoding='utf-8') as f:
            f.write(f"items {res['nItems']} rays {res['rays']} sec {res['sec']}\n== 박힌 물체 {len(res['pairs'])}종\n")
            for p in res['pairs']: f.write(f"{p['n']:4d} (완전히 {p['full']}) {p['a'][:44]} {p['ac']} 크기 {p['size']}  >>  {p['b'][:44]} {p['bc']} 크기 {p['bsize']}  예 {p['ex'][:3]}\n")
            f.write(f"== 한쪽에서만 보이는 판 {len(res['onesided'])}종\n")
            for p in res['onesided']: f.write(f"{p['n']:4d} {p['a'][:60]} {p['ac']} 크기 {p['size']} 그림 {p['map']}  예 {p['ex'][:3]}\n")
        print("tidy", await pg.evaluate("JSON.stringify(window.__tidy)"), flush=True)
        print('power', res.get('power'), 'items', res['nItems'], 'pairs', len(res['pairs']), 'onesided', len(res['onesided']), 'sec', res['sec'], 'errors', errors[:3], flush=True)
        await br.close(); await pw.stop()
    finally:
        srv.terminate()

asyncio.run(main())
