"""환원 연출(동굴 → 연구실 버튼 → 섬 위 흐름 → 스며듦 → 보호막 → 네이티 → 영상)을 실제 속도로 돌리며 장면마다 그림을 찍는다.
사용: python -X utf8 ch5_check_restore_shield.py <그림 폴더>
정적 서버가 필요하다: python -m http.server 8131 --directory C:/Users/dlgus/break_out"""
import asyncio, pathlib, sys, time
from playwright.async_api import async_playwright

OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
REPO = pathlib.Path(__file__).resolve().parents[2]
URL = 'http://127.0.0.1:8131/chapter05/index.html?team=12'
GPU = ["--use-gl=angle", "--use-angle=d3d11", "--ignore-gpu-blocklist"]
HOOK = "const tutWorld = goWorld;"
RENDERER = """()=>{const g=document.createElement('canvas').getContext('webgl');if(!g)return 'no-webgl';
const e=g.getExtension('WEBGL_debug_renderer_info');return e?g.getParameter(e.UNMASKED_RENDERER_WEBGL):'no-extension';}"""
VN = "!!document.getElementById('vn').dataset.on"


async def main():
    pw = await async_playwright().start()
    br = await pw.chromium.launch(args=GPU)
    ctx = await br.new_context(viewport={'width': 1280, 'height': 800}, reduced_motion='no-preference')
    await ctx.add_init_script("localStorage.setItem('void-reset','9999999999999');localStorage.setItem('void-sound','0');")
    await ctx.route('**/api/void/**', lambda r: r.abort())
    src = (REPO / 'chapter05/index.html').read_text(encoding='utf-8')
    assert HOOK in src
    src = src.replace(HOOK, HOOK + " window.__t = new Proxy({}, {get:(_, k)=> eval(String(k))});")
    await ctx.route('**/chapter05/index.html*', lambda rt: rt.fulfill(status=200, content_type='text/html; charset=utf-8', body=src))
    pg = await ctx.new_page(); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)[:300]))
    pg.on('console', lambda m: errors.append('console: ' + m.text[:300]) if m.type == 'error' and 'api/void' not in m.text and 'ERR_FAILED' not in m.text else None)
    await pg.goto(URL, wait_until='load', timeout=120000)
    print('renderer', await pg.evaluate(RENDERER), flush=True)
    for _ in range(240):
        if await pg.evaluate('!!(window.__dbg&&window.__dbg.setWorld&&window.__t)'): break
        await asyncio.sleep(.5)
    ev = pg.evaluate
    await ev("__dbg.tutEnd&&__dbg.tutEnd()")
    await pg.add_style_tag(content='#teamPick{display:none!important}')
    await ev("()=>{ __dbg.setWorld('island', true); }"); await asyncio.sleep(6)
    await ev("""()=>{ __t.MISSION_E.forEach(m=> __t.SCANS.push({id:'rec-' + m.id, mission:m.id, team:12, caption:'', author:'', captured:Date.now(), url:'', thumb:'', file:''}));
      __dbg.quest().set(['q1','q2','q3','q4','q5']); __t.rebuildIndex(); __t.rescan(); }""")
    await asyncio.sleep(3)
    await ev("()=>{ window.__rsDone = false; __t.restoreShow().then(()=>{ window.__rsDone = true; }); }")
    t0 = time.time(); shots = set(); pressed = False; vn_seen = 0

    async def shot(name):
        if name in shots: return
        shots.add(name); await pg.screenshot(path=str(OUT / f'{len(shots):02d}_{name}.jpg'), type='jpeg', quality=88)
        print(f'{time.time() - t0:5.1f}s shot {name}', await ev("__shieldFx()"), await ev("__restoreFx()"), flush=True)

    while time.time() - t0 < 150:
        if await ev("window.__rsDone"): break
        fx = await ev("__restoreFx()"); sh = await ev("__shieldFx()")
        lab = await ev("__simLaunch()")
        if await ev(VN):
            vn_seen += 1
            if vn_seen == 2 and not pressed and not lab: await shot('cave_dusk')
            if fx and fx['phase'] == 'hold': await shot('flow_done')
            if pressed and fx and not fx['on']: await shot('naty')
            if vn_seen >= 2: await ev("__dbg.quest().next()"); vn_seen = 0
        if lab == 'button' and not pressed:
            await asyncio.sleep(.8); await shot('lab_button'); await pg.click('#lrLaunch', force=True); pressed = True
        if fx and fx['phase'] == 'flow' and fx['tau'] > 4: await shot('flow')
        if fx and fx['phase'] == 'spread' and fx['k'] > 0.5: await shot('spread')
        if sh and sh['on']:
            for lim, nm in ((0.6, 'shield_ring'), (3.4, 'shield_rise'), (6.2, 'shield_close'), (6.6, 'shield_flash'), (8.6, 'shield_calm')):
                if sh['t'] >= lim and nm not in shots:
                    await shot(nm); break
        await asyncio.sleep(.2)
    await asyncio.sleep(1.5)
    print('done', await ev("window.__rsDone"), 'cinema hidden', await ev("document.getElementById('cinema').hidden"), 'shield', await ev("__shieldFx()"),
          'stars', await ev("__t.stars.visible"), 'fog', await ev("'#' + __t.sceneI.fog.color.getHexString()"), 'hour', await ev("document.getElementById('hr').value"), flush=True)
    print('film', await ev("(()=>{ const v = document.getElementById('cinemaV'); return {src:v.getAttribute('src'), muted:v.muted, ready:v.readyState, t:+v.currentTime.toFixed(1), err:v.error && v.error.code}; })()"), flush=True)
    await ev("()=>{ const v = document.getElementById('cinemaV'); v.pause(); document.getElementById('cinema').hidden = true; }")
    await asyncio.sleep(1); await shot('after')
    print('baked', await ev("JSON.stringify(__dbg.bakedAudit ? __dbg.bakedAudit() : 'none')"), flush=True)
    print('errors:', errors, flush=True)
    await br.close(); await pw.stop()

asyncio.run(main())
