# 관리자 버튼이 어떤 화면 위에서도 눌리는지: 화면을 덮는 고정 요소(대사 창·게임·카드·영상 등)를 하나씩 강제로 켜고,
# 관리자 버튼 가운데 지점의 맨 위 요소가 관리자 버튼인지 본다. 화면 크기 세 가지(노트북·태블릿 가로·세로).
# python -X utf8 scripts/pending/ch5_check_admin_btn.py
import asyncio, subprocess, sys, time, pathlib
from playwright.async_api import async_playwright
REPO = pathlib.Path(__file__).resolve().parents[2]; PORT = 8146
GPU = ['--use-gl=angle', '--use-angle=d3d11', '--ignore-gpu-blocklist']
busy = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq chrome-headless-shell.exe', '/NH'], capture_output=True).stdout.count(b'chrome-headless-shell')
if busy and '--force' not in sys.argv: sys.exit(f'chrome-headless-shell {busy} running')
JS = r"""() => { const b = document.getElementById('adminBtn'), out = {covers:0, blocked:[], base:null};
  const top = ()=>{ const r = b.getBoundingClientRect(); if(r.width < 20 || r.height < 20) return 'no-size'; const t = document.elementFromPoint(r.x + r.width/2, r.y + r.height/2); return (t === b || b.contains(t)) ? 'ok' : (t ? (t.id || t.className || t.tagName) : 'none'); };
  out.base = top(); const W = innerWidth, H = innerHeight;
  const cands = [...document.querySelectorAll('body *')].filter(e=>{ if(e === b || b.contains(e) || e.id === 'adminDlg' || e.closest('#adminDlg')) return false; const c = getComputedStyle(e); return c.position === 'fixed' && e.id; });
  for(const e of cands){ const keep = e.getAttribute('style'), hid = e.hidden, on = e.hasAttribute('data-on'), cls = e.className;
    e.hidden = false; e.setAttribute('data-on', ''); e.classList.add('on', 'open', 'show'); e.style.display = e.style.display === 'none' ? '' : e.style.display; if(getComputedStyle(e).display === 'none') e.style.display = 'block';
    const r = e.getBoundingClientRect(); if(r.width >= W*.6 && r.height >= H*.6){ out.covers++; const t = top(); if(t !== 'ok') out.blocked.push(e.id + '→' + t); }
    if(keep === null) e.removeAttribute('style'); else e.setAttribute('style', keep); e.hidden = hid; if(!on) e.removeAttribute('data-on'); e.className = cls; }
  for(const k of ['walk', 'island', 'sheet', 'admkey', 'teamdev']){ document.body.classList.add(k); const t = top(); if(t !== 'ok') out.blocked.push('body.' + k + '→' + t); document.body.classList.remove(k); }
  return out; }"""
async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=str(REPO), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5)
    try:
        pw = await async_playwright().start(); br = await pw.chromium.launch(args=GPU)
        for w, h in ((1366, 768), (1180, 820), (820, 1180)):
            ctx = await br.new_context(viewport={'width': w, 'height': h}, has_touch=w < 1300)
            await ctx.add_init_script("localStorage.setItem('void-sound','0');")
            await ctx.route('**/api/void/**', lambda r: r.abort())
            pg = await ctx.new_page()
            await pg.goto(f'http://127.0.0.1:{PORT}/chapter05/index.html?world=island&team=1', wait_until='domcontentloaded', timeout=120000)
            for _ in range(480):
                try:
                    if await pg.evaluate("typeof window.__dbg!=='undefined' && !!window.__tidy"): break
                except Exception: pass
                await asyncio.sleep(.25)
            await asyncio.sleep(4)
            print(w, h, await pg.evaluate(JS), flush=True)
            await ctx.close()
        await br.close(); await pw.stop()
    finally:
        srv.terminate()
asyncio.run(main())
