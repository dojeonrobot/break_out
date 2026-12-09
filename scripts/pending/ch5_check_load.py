"""섬을 배치(batch)된 평소 상태로 열어 페이지 오류가 없는지 본다. 조 선택 전과 ?team=1 두 경로.
사용: python -X utf8 ch5_check_load.py [--force]"""
import asyncio, pathlib, subprocess, sys, time
from playwright.async_api import async_playwright

busy = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq chrome-headless-shell.exe', '/NH'], capture_output=True).stdout.count(b'chrome-headless-shell')
if busy and '--force' not in sys.argv: sys.exit(f'chrome-headless-shell {busy} running')
REPO = pathlib.Path(__file__).resolve().parents[2]; PORT = 8144
GPU = ["--use-gl=angle", "--use-angle=d3d11", "--ignore-gpu-blocklist"]
REN = """() => { const g = document.createElement('canvas').getContext('webgl'); if(!g) return 'no-webgl'; const e = g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'no-ext'; }"""


async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=str(REPO), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5)
    try:
        pw = await async_playwright().start(); br = await pw.chromium.launch(args=GPU)
        for q in ('?world=island', '?world=island&team=1', ''):
            ctx = await br.new_context(viewport={'width': 1280, 'height': 800})
            await ctx.add_init_script("localStorage.setItem('void-sound','0');")
            await ctx.route('**/api/void/**', lambda r: r.abort())
            pg = await ctx.new_page(); errors = []; warns = []
            pg.on('pageerror', lambda e: errors.append(str(e)[:300]))
            pg.on('console', lambda m: warns.append(m.text[:200]) if m.type in ('warning', 'error') and 'tidy' in m.text else None)
            await pg.goto(f'http://127.0.0.1:{PORT}/chapter05/index.html{q}', wait_until='domcontentloaded', timeout=120000)
            for _ in range(480):
                try:
                    if await pg.evaluate("typeof window.__dbg!=='undefined' && !!window.__tidy"): break
                except Exception: pass
                await asyncio.sleep(.25)
            await asyncio.sleep(6)
            print(repr(q), 'renderer', (await pg.evaluate(REN))[:40], 'tidy', await pg.evaluate("window.__tidy ? [window.__tidy.instances, window.__tidy.sets, window.__tidy.cleared, window.__tidy.backs, window.__tidy.signs, window.__tidy.hedged] : null"), 'adminBtn', await pg.evaluate("(()=>{const b=document.getElementById('adminBtn'),c=getComputedStyle(b),r=b.getBoundingClientRect(),t=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return [c.display,c.zIndex,c.visibility,t===b||b.contains(t)]})()"), 'pageerror', errors[:3], 'tidy warn', warns[:2], flush=True)
            await ctx.close()
        await br.close(); await pw.stop()
    finally:
        srv.terminate()

asyncio.run(main())
