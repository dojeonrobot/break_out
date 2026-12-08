"""보이드의 기록 서버 보안 점검 (2026-12-08). 임시 데이터 폴더가 아니라 저장소의 server/data를 쓰므로 끝나면 지운다.
사용: python -X utf8 ch5_check_server_security.py   (8096이 비어 있어야 함)"""
import json, os, pathlib, subprocess, sys, time, urllib.request, urllib.error
REPO = pathlib.Path(__file__).resolve().parents[2]
env = dict(os.environ, CH5_ADMIN_KEY='testkey-1', VOID_STATIC='0', VOID_PORT='8096')
srv = subprocess.Popen([sys.executable, str(REPO / 'server/ch5_void_server.py')], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
B = 'http://127.0.0.1:8096/api/void'


def call(path, body=None, headers=None, raw=None):
    h = {'Content-Type': 'application/json'}; h.update(headers or {})
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    try:
        r = urllib.request.urlopen(urllib.request.Request(B + path, data=data, headers=h), timeout=20)
        return r.status, json.loads(r.read() or b'{}'), r.headers
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b'{}'), e.headers


fails = []
def ok(name, cond, info=''):
    print('OK  ' if cond else 'FAIL', name, info, flush=True)
    if not cond: fails.append(name)

try:
    for _ in range(40):
        try:
            call('/state'); break
        except Exception:
            time.sleep(.25)
    c, j, h = call('/state'); ok('상태 읽기', c == 200 and h.get('X-Content-Type-Options') == 'nosniff')
    c, j, _ = call('/quest', {'team': 3, 'dev': 'abc123', 'tut': True}); ok('정상 진행 저장', c == 200 and 'a' in j['quests'].get('3', {}), c)
    c, j, _ = call('/quest', {'team': 3, 'letter': '"><img src=x onerror=alert(1)>', 'tut': True}); ok('이상한 태블릿 이름 거절', c == 400, c)
    c, j, _ = call('/state'); ok('이상한 이름이 저장되지 않음', list(j['quests'].get('3', {})) == ['a'], list(j['quests'].get('3', {})))
    c, j, _ = call('/quest', None, raw=b'[1,2]'); ok('객체가 아닌 본문 거절', c == 400, c)
    c, j, _ = call('/quest', {'team': 3, 'dev': 'abc123', 'tut': True}, {'Origin': 'https://evil.example', 'Host': 'breakout.doroedu.co.kr'}); ok('다른 사이트 요청 거절', c == 403, c)
    c, j, _ = call('/quest', {'team': 3, 'dev': 'abc123', 'tut': True}, {'Origin': 'https://breakout.doroedu.co.kr', 'Host': 'breakout.doroedu.co.kr'}); ok('우리 주소 요청 통과', c == 200, c)
    c, j, _ = call('/thumb/zzzzzzzz'); ok('모르는 스캔 미리보기는 바깥으로 안 나감', c == 404, c)
    t = time.time(); c, j, _ = call('/admin/state', headers={'X-Admin-Key': 'nope'}); ok('틀린 비밀번호 거절·지연', c == 403 and time.time() - t >= .95, round(time.time() - t, 2))
    t = time.time(); c, j, _ = call('/admin/state', headers={'X-Admin-Key': 'testkey-1'}); ok('맞는 비밀번호 바로 통과', c == 200 and time.time() - t < .5)
    c, j, _ = call('/team_reset', {'team': 3, 'confirm': 'AGAIN'}, {'X-Admin-Key': 'testkey-1'}); ok('조 초기화(비밀번호 있음)', c == 200 and '3' not in j['quests'], c)
    c, j, _ = call('/admin/reset', {'confirm': 'RESET'}, {'X-Admin-Key': 'testkey-1'}); ok('전체 초기화', c == 200, c)
finally:
    srv.kill(); srv.wait()
    for f in (REPO / 'server/data/ch5_void.json',):
        try: f.unlink()
        except OSError: pass
print('FAILS', fails)
