# 관리자 비밀번호 창 점검: 관리자 버튼 → 가려진 입력칸(type=password)이 뜨는지, 틀린 값은 거절되고 맞는 값(시험 서버 0101)은 관리자 화면이 열리는지, Esc로 닫히는지.
# 덤으로 배전선 퍼즐 판(칸 수·화면 안에 다 들어오는지)도 찍는다.
# python -X utf8 scripts/pending/ch5_with_servers.py scripts/pending/ch5_check_admin_pw.py <그림 폴더>
import asyncio, re, sys, os
from playwright.async_api import async_playwright
STATIC = 'http://127.0.0.1:8097'; API = 'http://127.0.0.1:8096'; OUT = sys.argv[1]
async def main():
    os.makedirs(OUT, exist_ok=True)
    async with async_playwright() as pw:
        br = await pw.chromium.launch(args=['--use-gl=angle', '--use-angle=d3d11', '--ignore-gpu-blocklist'])
        for i, (w, h) in enumerate(((1366, 768), (820, 1180), (1180, 820))):
            ctx = await br.new_context(viewport={'width': w, 'height': h}); rq = ctx.request
            async def route(r):
                q = r.request; res = await rq.fetch(q.url.replace(STATIC, API), method=q.method, data=q.post_data_buffer, headers={k: v for k, v in q.headers.items() if k not in ['host', 'origin', 'referer']})
                await r.fulfill(status=res.status, body=await res.body(), headers={'content-type': res.headers.get('content-type', 'application/json')})
            await ctx.route(re.compile(r'.*/api/void/.*'), route)
            async def hook(r):   # 점검용 창구(__ev)는 받아 온 본문에만 끼운다
                res = await r.fetch(); body = (await res.text()).replace('function yardBuild(){', 'window.__ev = s=> eval(s);\nfunction yardBuild(){', 1); await r.fulfill(response=res, body=body)
            await ctx.route(re.compile(r'.*/chapter05/index[.]html.*'), hook)
            await ctx.add_init_script("localStorage.setItem('void-sound','0');")
            pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:150]))
            await pg.goto(STATIC + '/chapter05/index.html?world=island&team=9', wait_until='domcontentloaded', timeout=120000)
            for _ in range(480):
                try:
                    if await pg.evaluate("typeof window.__dbg!=='undefined' && !!window.__tidy"): break
                except Exception: pass
                await asyncio.sleep(.25)
            await asyncio.sleep(4)
            has = "!!document.getElementById('pwDlg')"; adm = "document.body.classList.contains('admin')"; tap = "document.getElementById('adminBtn').click()"
            await pg.evaluate(tap); await asyncio.sleep(.4)
            await pg.keyboard.type('zz99'); await asyncio.sleep(.3)
            await pg.screenshot(path=os.path.join(OUT, f'pw_{i}.png'))
            info = await pg.evaluate("(()=>{const i=document.getElementById('pwIn');return i ? [i.type, i.value.length, document.activeElement===i] : null})()")
            await pg.keyboard.press('Enter'); await asyncio.sleep(1.2)
            wrong = [await pg.evaluate(has), await pg.evaluate(adm)]
            await pg.evaluate(tap); await asyncio.sleep(.4); await pg.keyboard.press('Escape'); await asyncio.sleep(.3)
            esc = [await pg.evaluate(has), await pg.evaluate(adm)]
            await pg.evaluate(tap); await asyncio.sleep(.4); await pg.keyboard.type('0101'); await pg.keyboard.press('Enter'); await asyncio.sleep(1.5)
            right = [await pg.evaluate(has), await pg.evaluate(adm), await pg.evaluate("(document.getElementById('toast')||{}).textContent")]
            print(w, h, 'input', info, 'wrong', wrong, 'esc', esc, 'right', right, 'pageerror', errs, flush=True)
            await pg.evaluate("__ev(\"closeAdmin && 0\")") if False else None
            await pg.evaluate("__ev(\"document.body.classList.remove('admin'); $('adminDlg').hidden = true; yardBuild(); $('yardDlg').dataset.on = '1';\")"); await asyncio.sleep(.6)
            yd = await pg.evaluate("(()=>{const b=document.getElementById('ydBoard'),r=b.getBoundingClientRect(),c=b.querySelector('button').getBoundingClientRect();return {cells:b.children.length, board:[Math.round(r.width),Math.round(r.height)], cell:Math.round(c.width), fits:r.top>=0&&r.bottom<=innerHeight&&r.left>=0&&r.right<=innerWidth}})()")
            print('   yard', yd, flush=True)
            await pg.screenshot(path=os.path.join(OUT, f'yard_{i}.png'))
            await ctx.close()
        await br.close()
asyncio.run(main())
