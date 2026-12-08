#!/usr/bin/env python3
"""챕터 5 「도로그램」 실시간 피드 서버 (표준 라이브러리만 사용, 추가 설치 없음).

학생 화면(chapter05/feed.html)과 운영자 화면(chapter05/feed-admin.html)이 쓰는 API를 제공한다.
- 게시글/판별 저장: server/data/ch5_feed.json (gitignore)
- 업로드·AI 이미지: server/data/uploads/
- 실시간 반영: SSE(/api/ch5/stream). 무언가 바뀌면 version을 올려 알리고, 화면은 /api/ch5/state를 다시 받는다.
- AI 이미지: Gemini 이미지 모델(나노바나나 2)을 서버에서 호출. 키는 환경변수 GEMINI_API_KEY.

실행:
    python server/ch5_feed_server.py            # http://localhost:8095/chapter05/feed.html
환경변수:
    CH5_PORT=8095  CH5_HOST=127.0.0.1  CH5_ADMIN_KEY=<운영자 비밀번호>
    GEMINI_API_KEY=...  GEMINI_IMAGE_MODEL=gemini-3.1-flash-image  GEMINI_TEXT_MODEL=gemini-2.5-flash
    CH5_AI_QUOTA=8 (조당 AI 이미지 횟수)  CH5_STATIC=1 (저장소 파일도 서빙, 로컬 확인용)
"""
import base64
import copy
import hashlib
import ch5_media
from pathlib import Path
import json
import os
import queue
import random
import re
import threading
import time
import urllib.error
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA_DIR = os.path.join(HERE, 'data')
UPLOAD_DIR = os.path.join(DATA_DIR, 'uploads')
DB_PATH = os.path.join(DATA_DIR, 'ch5_feed.json')
SEED_PATH = os.path.join(HERE, 'ch5_seed.json')

PORT = int(os.environ.get('CH5_PORT', '8095'))
HOST = os.environ.get('CH5_HOST', '127.0.0.1')
ADMIN_KEY = os.environ.get('CH5_ADMIN_KEY') or ''
if not ADMIN_KEY:   # 고정 기본값 없음 (2026-10-30 보안 점검): 미설정이면 시작마다 임시 값을 만들어 로그에 찍는다
    import secrets
    ADMIN_KEY = secrets.token_hex(3)
    print('CH5_ADMIN_KEY 미설정: 이번 실행의 임시 운영자 비밀번호 = ' + ADMIN_KEY, flush=True)
GEMINI_KEY = os.environ.get('GEMINI_API_KEY', '')
IMAGE_MODEL = os.environ.get('GEMINI_IMAGE_MODEL', 'gemini-3.1-flash-image')
TEXT_MODEL = os.environ.get('GEMINI_TEXT_MODEL', 'gemini-2.5-flash')
AI_QUOTA = int(os.environ.get('CH5_AI_QUOTA', '8'))
SERVE_STATIC = os.environ.get('CH5_STATIC', '1') == '1'

MAX_TEAM_COUNT = 8
DEFAULT_TEAM_COUNT = MAX_TEAM_COUNT
NEWS_SECTIONS = ('정치', '경제', '사회', '문화', '지역')
POSTS_PER_ROUND = 1       # 2026-11-10: 조마다 라운드(형식)당 1개. 진짜/가짜와 주제는 서버가 배정한다(ch5_topics.json)
MIN_POSTS_PER_ROUND = 1
TOPICS_PATH = os.path.join(HERE, 'ch5_topics.json')
MAX_POSTS_PER_TEAM = POSTS_PER_ROUND * 3
MAX_UPLOAD = 6 * 1024 * 1024
PHASES = ['read', 'make', 'judge', 'reveal']
ROUNDS = ['news', 'shorts', 'story']   # 2026-11-09: 라운드마다 한 형식 (뉴스 → 쇼츠 → 스토리), 라운드 안에서 만들기 → 판별 → 정답 공개
FORMATS = {'news', 'story', 'shorts'}
FORMAT_ALIAS = {'sns': 'shorts', 'witness': 'shorts', 'notice': 'news'}   # 예전 자료 형식 변환
VERDICTS = {'real', 'fake', 'unsure'}
THUMB_TPLS = {'auto', 'frame', 'full', 'cam', 'pola', 'collage', 'black', 'text'}
CRITERIA = {'who', 'when', 'witness', 'cross'}
AUTHOR_KINDS = {'official', 'press', 'creator', 'person'}   # 공식 계정·언론사·크리에이터·일반 계정
RESERVED_HANDLES = {'doroland', 'doroilbo', 'seohaenews', 'coaster_guy', 'dorogram_admin'}   # 자료실 등록 계정과 관리자 계정
MAX_EXTRA_IMAGES = 3
# 아이들이 입력하는 AI 프롬프트에서 막을 말 (모델 자체 안전 필터와 별도로 한 번 더 거른다)
BLOCKED_WORDS = ['피가', '피투성', '시체', '죽이', '살인', '총으로', '칼로', '야한', '벗은', '나체', '대통령', '연예인',
                 '아이돌', '유튜버', '실제 사람', '자살', '마약', '담배', '술 마시']
AI_STYLE = ('어린이 교육 캠프용 이미지다. 실존 인물, 유명인, 실제 브랜드 로고, 폭력적이거나 선정적인 표현은 넣지 않는다. '
            '도로랜드는 바다 위 섬에 있는 놀이공원이다(관람차, 회전목마, 롤러코스터, 사파리, 음악 장치 하모니아, 야외 공연장 그랜드 스테이지, 귀신의 집 팬텀 하우스). ')

lock = threading.RLock()
listeners = []
listeners_lock = threading.Lock()


def now_ms():
    return int(time.time() * 1000)


SEED_IMG_DIR = os.path.join(HERE, 'seed_images')


def seed_templates():
    with open(SEED_PATH, encoding='utf-8') as f:
        return json.load(f)


def load_seed_posts(seeds=None):
    """운영실 자료(정답이 정해진 게시물). 판별 화면에서 조 게시물과 구별되지 않도록 id는 무작위로 새로 붙인다.
    seed의 images({키: 영어 설명})는 seed_images/<id>-<키>.jpg 파일을 업로드 폴더로 복사해 imageId로 바꾸고,
    slides/scenes의 img 키도 같은 imageId로 바꾼다. 'main' 키가 대표 사진(imageId)이 된다."""
    if seeds is None:
        seeds = seed_templates()
    out = []
    for i, s in enumerate(seeds):
        p = {k: copy.deepcopy(v) for k, v in s.items() if k not in ('id', 'image', 'images', 'imagePrompt', 'imagePromptEn')}
        p['format'] = FORMAT_ALIAS.get(p.get('format'), p.get('format'))
        p.update(id='p' + uuid.uuid4().hex[:10], seedKey=s.get('id'), team=0, status='approved', seed=True,
                 createdAt=now_ms() - (len(seeds) - i) * 1000, imageId=None)
        ids = {}
        for key in (s.get('images') or {}):
            fp = os.path.join(SEED_IMG_DIR, f"{s['id']}-{key}.jpg")
            if os.path.exists(fp):
                with open(fp, 'rb') as f:
                    raw = f.read()
                name = hashlib.md5(raw).hexdigest() + '.jpg'
                path = os.path.join(UPLOAD_DIR, name)
                if not os.path.exists(path):
                    with open(path, 'wb') as f:
                        f.write(raw)
                ids[key] = name
        p['imageId'] = ids.get('main') or (next(iter(ids.values())) if ids else None)
        p['extraImages'] = [v for k, v in ids.items() if v != p['imageId']]
        for part in ('slides', 'scenes'):
            for item in p.get(part) or []:
                item['imageId'] = ids.get(item.pop('img', None) or '') or None
        out.append(p)
    return out


def load_topics():
    try:
        with open(TOPICS_PATH, encoding='utf-8') as f:
            t = json.load(f)
        out = {fmt: t.get(fmt, {'real': [], 'fake': []}) for fmt in ROUNDS}
        for fmt in out.values():
            for kind in ('real', 'fake'):
                for tp in fmt.get(kind, []):
                    tp.setdefault('keep', ''); tp.setdefault('catch', ''); tp.setdefault('tip', ''); tp.setdefault('desc', '')
                    # brief: 옛 화면·옛 배정과 맞추려고 한 줄로도 둔다 (요령은 넣지 않음)
                    tp.setdefault('brief', ('그대로 쓸 것: ' + tp['keep']) if tp['keep'] else ('실제 기록: ' + tp['catch']) if tp['catch'] else '')
        return out
    except (OSError, json.JSONDecodeError):
        return {fmt: {'real': [], 'fake': []} for fmt in ROUNDS}


TOPICS = load_topics()


def topic_fields(topic):
    """배정에 실어 보내는 주제 칸. keep=그대로 쓸 것, catch=들통나는 곳, tip=쓰는 요령(해설에는 안 나옴)."""
    return {'topicId': topic.get('id', ''), 'title': topic.get('title', ''), 'doc': topic.get('doc', ''), 'brief': topic.get('brief', ''),
            'keep': topic.get('keep', ''), 'catch': topic.get('catch', ''), 'tip': topic.get('tip', ''), 'desc': topic.get('desc', '')}


def asg_view(a, fmt):
    """배정을 화면에 보낼 때 주제 파일의 지금 내용으로 채운다(주제 파일을 고치기 전에 뽑힌 배정도 새 칸이 보이게)."""
    if not a:
        return a
    for tp in TOPICS.get(fmt, {}).get(a.get('truth'), []):
        if tp.get('id') == a.get('topicId'):
            return dict(a, **topic_fields(tp))
    return a


# 사진첩의 항목 순서는 분류별 추천 순서다. 전체 보기에는 각 분류에서 한 장씩 번갈아 보여 준다.
ALBUM = []
ALBUM_IDS = set()


def load_album():
    from itertools import zip_longest
    with open(os.path.join(HERE, 'ch5_album.json'), encoding='utf-8') as f:
        catalog = json.load(f)

    ALBUM.clear()
    ALBUM_IDS.clear()
    groups = []
    for place, photos in catalog.items():
        group = []
        for photo in photos:
            with open(os.path.join(HERE, photo['file']), 'rb') as f:
                raw = f.read()
            name = hashlib.md5(raw).hexdigest() + '.jpg'
            if name in ALBUM_IDS:
                continue
            dst = os.path.join(UPLOAD_DIR, name)
            if not os.path.exists(dst):
                with open(dst, 'wb') as f:
                    f.write(raw)
            group.append({'img': name, 'place': place, 'title': photo['title']})
            ALBUM_IDS.add(name)
        groups.append(group)
    ALBUM.extend(photo for row in zip_longest(*groups) for photo in row if photo)

    # 예전 사진첩에서 골라 둔 원본도 게시물 삭제 시 함께 지워지지 않게 한다.
    for filename in os.listdir(SEED_IMG_DIR):
        if filename.endswith('.jpg'):
            with open(os.path.join(SEED_IMG_DIR, filename), 'rb') as f:
                ALBUM_IDS.add(hashlib.md5(f.read()).hexdigest() + '.jpg')


def unused_topics(rd, truth, assignments):
    # 잠시 줄인 조도 같은 번호로 돌아오면 기존 주제를 이어 쓴다.
    taken = {a.get('topicId') for team, a in assignments.items() if 1 <= int(team) <= MAX_TEAM_COUNT}
    return [topic for topic in TOPICS[rd][truth] if topic['id'] not in taken]


def ensure_assignment(n=None):
    """이번 라운드에서 아직 배정이 없는 조만 채운다. lock 안에서."""
    rd = DB['round']
    cur = DB['assign'].setdefault(rd, {})
    n = DB['teamCount'] if n is None else n
    teams = [str(team) for team in range(1, n + 1)]
    missing = [team for team in teams if team not in cur]
    random.shuffle(missing)
    remaining = {'real': n // 2, 'fake': n - n // 2}
    for team in teams:
        if team in cur:
            remaining[cur[team]['truth']] -= 1
    planned = cur.copy()
    for team in missing:
        for truth in sorted(remaining, key=remaining.get, reverse=True):
            pool = unused_topics(rd, truth, planned)
            if pool:
                planned[team] = dict(topic_fields(random.choice(pool)), truth=truth, assignmentId=uuid.uuid4().hex)
                remaining[truth] -= 1
                break
        else:
            raise ValueError('배정할 수 있는 주제가 없습니다.')
    cur.update(planned)
    return bool(missing)


def refresh_unstarted_topics():
    """빠지거나 겹친 옛 주제는 글을 쓰기 전인 조에 한해 교체한다."""
    rd = DB['round']
    assigned = DB['assign'].get(rd, {})
    posted = {str(p['team']) for p in DB['posts'] if not p.get('seed') and p.get('format') == rd}
    changed = False
    for truth, topics in TOPICS.get(rd, {}).items():
        if not topics:
            continue
        valid = {t['id'] for t in topics}
        used = {a.get('topicId') for team, a in assigned.items() if int(team) <= MAX_TEAM_COUNT
                and a.get('truth') == truth and (a.get('started') or team in posted)}
        pending = []
        for team, a in assigned.items():
            if int(team) > MAX_TEAM_COUNT or a.get('truth') != truth or a.get('started') or team in posted:
                continue
            topic_id = a.get('topicId')
            if topic_id in valid and topic_id not in used:
                used.add(topic_id)
            else:
                pending.append(a)
        for a in pending:
            pool = [t for t in topics if t['id'] not in used]
            if not pool:
                continue
            topic = random.choice(pool)
            a.update(topic_fields(topic), assignmentId=uuid.uuid4().hex)
            used.add(topic['id'])
            changed = True
    return changed


def quiz_posts(rd=None):
    rd = rd or DB.get('round')
    return [p for p in DB['posts'] if not p.get('seed') and p['status'] == 'approved' and p.get('format') == rd]


def quiz_start():
    """판별을 한 문제씩 동시에: 이번 라운드 조 게시물을 무작위 순서로 늘어놓고 첫 문제를 연다. lock 안에서."""
    import random
    ids = [p['id'] for p in quiz_posts()]
    random.shuffle(ids)
    DB['quiz'] = {'round': DB.get('round'), 'order': ids, 'idx': 0, 'open': bool(ids), 'revealed': False, 'startedAt': now_ms()}


def quiz():
    q = DB.get('quiz')
    return q if q and q.get('round') == DB.get('round') else None


def quiz_current():
    q = quiz()
    if not q or q['idx'] >= len(q['order']):
        return None
    return find_post(q['order'][q['idx']])


STAGE_MINUTES = {'read': 10, 'make': 15, 'judge': 10, 'reveal': 5}


def stage_timer():
    step = DB['round'] + ':' + DB['phase']
    timer = DB.get('timer') or {}
    if timer.get('step') != step:
        duration = STAGE_MINUTES[DB['phase']] * 60000
        timer = {'step': step, 'end': now_ms() + duration, 'left': None}
        DB['timer'] = timer
    if not timer.get('stageId'):
        timer['stageId'] = uuid.uuid4().hex
    return timer


def fresh_db():
    return {'classId': uuid.uuid4().hex, 'version': 1, 'phase': 'read', 'round': ROUNDS[0], 'teamCount': DEFAULT_TEAM_COUNT, 'posts': load_seed_posts(), 'judgments': {},
            'aiUsed': {}, 'assign': {}, 'quiz': None, 'updatedAt': now_ms()}


def read_db():
    if not os.path.exists(DB_PATH):
        return fresh_db()
    with open(DB_PATH, encoding='utf-8') as f:
        db = json.load(f)
    db['teamCount'] = min(db.get('teamCount', DEFAULT_TEAM_COUNT), MAX_TEAM_COUNT)
    db.setdefault('round', ROUNDS[0])
    db.setdefault('assign', {})
    db.setdefault('quiz', None)
    return db


def sync_examples(db):
    """예시 내용만 원본과 맞춘다. 수업 게시물 ID와 그 ID에 연결된 판정은 유지한다."""
    examples = {p['seedKey']: p for p in load_seed_posts()}
    by_title = {(p['format'], p.get('title') or p['body']): key for key, p in examples.items()}
    seen = set()
    changed = False
    # 같은 예시가 여러 번 저장된 옛 수업에서는 현재 사용 중인 게시물을 우선한다.
    for post in sorted((p for p in db['posts'] if p.get('seed')), key=lambda p: p['status'] == 'retired'):
        key = post.get('seedKey') or by_title.get((post['format'], post.get('title') or post.get('body')))
        # 스토리에서 쇼츠로 옮긴 무료입장권 예시의 기존 게시물과 판정을 잇는다.
        if key == 't-ticket':
            key = 's-ticket'
        if key not in examples or key in seen:
            if post['status'] != 'retired':
                post['status'] = 'retired'
                changed = True
            continue
        seen.add(key)
        current = dict(examples[key], id=post['id'], createdAt=post['createdAt'])
        if post != current:
            post.clear()
            post.update(current)
            changed = True
    for key, post in examples.items():
        if key not in seen:
            db['posts'].append(post)
            changed = True
    return changed


os.makedirs(UPLOAD_DIR, exist_ok=True)
DB = None   # main()에서 불러온다 (운영실 자료 사진을 넣는 store_image가 아래에 정의돼 있어서)


def save_and_broadcast():
    """DB를 저장하고 열려 있는 모든 화면에 바뀌었다고 알린다. lock 안에서 호출할 것."""
    stage_timer()
    DB['version'] += 1
    DB['updatedAt'] = now_ms()
    tmp = DB_PATH + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(DB, f, ensure_ascii=False)
    os.replace(tmp, DB_PATH)
    msg = json.dumps({'v': DB['version'], 'phase': DB['phase']})
    with listeners_lock:
        for q in list(listeners):
            q.put(msg)


def remove_posts(posts):
    """게시물과 그 판별 기록, 다른 글이 안 쓰는 업로드 사진 파일을 지운다. lock 안에서 호출할 것."""
    ids = {p['id'] for p in posts}
    DB['posts'] = [p for p in DB['posts'] if p['id'] not in ids]
    DB['judgments'] = {k: v for k, v in DB['judgments'].items() if k.rsplit(':', 1)[0] not in ids}
    def media_ids(post):
        edit = post.get('shortEdit') or {}
        return {c['id'] for c in edit.get('clips', [])} | {edit.get('bgm', '')}
    keep_media = {key for post in DB['posts'] for key in media_ids(post)}
    for key in {key for post in posts for key in media_ids(post)} - keep_media:
        if re.fullmatch(r'[a-f0-9]{32}', key):
            ch5_media.remove_ready(ch5_media.folder(DATA_DIR, DB['classId']), key)
    still = {p.get('imageId') for p in DB['posts']} | {p.get('thumbImageId') for p in DB['posts']}
    for p in DB['posts']:
        still.update(p.get('extraImages') or [])
        still.update(c.get('poster') for c in (p.get('shortEdit') or {}).get('clips', []))
    for p in posts:
        for img in (p.get('imageId'), p.get('thumbImageId'), *(p.get('extraImages') or []), *(c.get('poster') for c in (p.get('shortEdit') or {}).get('clips', []))):
            if img and img not in still and img not in ALBUM_IDS and re.fullmatch(r'[a-f0-9]{32}\.(jpg|png|webp)', img):
                try:
                    os.remove(os.path.join(UPLOAD_DIR, img))
                except OSError:
                    pass
                DB.get('aiImages', {}).pop(img, None)


def find_post(pid):
    return next((p for p in DB['posts'] if p['id'] == pid), None)


def judgment_key(pid, team):
    return f'{pid}:{team}'


def round_idx(fmt):
    return ROUNDS.index(fmt) if fmt in ROUNDS else 0


def post_revealed(p):
    """지난 라운드 글, 정답 공개 단계의 글, 판별(퀴즈) 중에는 이미 마감한 문제가 공개된 것."""
    i, cur = round_idx(p.get('format')), round_idx(DB.get('round'))
    if i < cur or (i == cur and DB['phase'] == 'reveal'):
        return True
    q = quiz()
    if i == cur and DB['phase'] == 'judge' and q and p['id'] in q['order']:
        k = q['order'].index(p['id'])
        return k < q['idx'] or (k == q['idx'] and q['revealed'])
    return False


def post_open(p):
    """다른 조 게시물은 판별(퀴즈)에서 그 문제 차례가 됐을 때부터 보인다."""
    i, cur = round_idx(p.get('format')), round_idx(DB.get('round'))
    if i < cur or (i == cur and DB['phase'] == 'reveal'):
        return True
    q = quiz()
    if i == cur and DB['phase'] == 'judge' and q and p['id'] in q['order']:
        return q['order'].index(p['id']) <= q['idx']
    return False


def any_revealed():
    return round_idx(DB.get('round')) > 0 or DB['phase'] == 'reveal'


def round_covers():
    """라운드 타일용 예시 사진 4장씩(형식별). 사진 id만 보내며 글 내용·정답은 없다."""
    out = {}
    for f in ROUNDS:
        items = [{'img': p.get('thumbImageId') or p.get('imageId'), 'title': (p.get('thumbTitle') or p.get('title') or (p.get('body') or '').split('\n')[0])[:60],
                  'name': (p.get('author') or {}).get('name', '')}
                 for p in DB['posts'] if p.get('seed') and p.get('format') == f and p['status'] != 'retired' and (p.get('imageId') or p.get('thumbImageId'))]
        out[f] = items[:4]
    return out


def round_progress():
    """이번 라운드 현황(내용 없이 숫자만): 올린 조, 조마다 판별한 수, 조 게시물 수. 진행 화면·운영자 막대용."""
    rd = DB.get('round')
    posts = [p for p in DB['posts'] if not p.get('seed') and p['status'] == 'approved' and p.get('format') == rd]
    ids = {p['id'] for p in posts}
    judged = {}
    for k in DB['judgments']:
        pid, t = k.rsplit(':', 1)
        if pid in ids:
            judged[t] = judged.get(t, 0) + 1
    returned = sorted({p['team'] for p in DB['posts'] if not p.get('seed') and p['status'] == 'returned' and p.get('format') == rd})
    counts = {}
    for p in posts:
        counts[str(p['team'])] = counts.get(str(p['team']), 0) + 1
    cur = quiz_current()
    voted = sorted(int(k.rsplit(':', 1)[1]) for k in DB['judgments'] if cur and k.startswith(cur['id'] + ':')) if cur else []
    return {'submitted': sorted({p['team'] for p in posts if counts[str(p['team'])] >= MIN_POSTS_PER_ROUND}), 'counts': counts, 'judged': judged, 'posts': len(posts), 'returned': returned,
            'seeds': sum(1 for p in DB['posts'] if p.get('seed') and p['status'] == 'approved' and p.get('format') == rd), 'voted': voted}


def compute_scores(only_round=None):
    """점수(2026-11-10): 맞힌 판별 1점, 작성 조는 틀린 조마다 1점(가짜를 진짜로 믿게 해도, 진짜를 가짜로 보게 해도). 마감된 문제만 합산."""
    n = DB['teamCount']
    scores = {t: {'team': t, 'correct': 0, 'fooled': 0, 'judged': 0, 'total': 0, 'judgable': 0} for t in range(1, n + 1)}
    for p in DB['posts']:
        if p['status'] != 'approved' or p.get('seed') or not post_revealed(p):
            continue
        if only_round and p.get('format') != only_round:
            continue
        truth = p['secret'].get('truth', 'fake')
        for t in range(1, n + 1):
            if t == p['team']:
                continue
            scores[t]['judgable'] += 1
            j = DB['judgments'].get(judgment_key(p['id'], t))
            if not j or j['verdict'] not in ('real', 'fake'):
                continue
            scores[t]['judged'] += 1
            if j['verdict'] == truth:
                scores[t]['correct'] += 1
            elif p['team'] in scores:
                scores[p['team']]['fooled'] += 1
    rows = list(scores.values())
    for r in rows:
        r['total'] = r['correct'] + r['fooled']
    rows.sort(key=lambda r: (-r['total'], r['team']))
    return rows


def verdict_counts(pid):
    c = {'real': 0, 'fake': 0, 'unsure': 0, 'teams': {'real': [], 'fake': []}}
    for k, j in DB['judgments'].items():
        if k.startswith(pid + ':'):
            v = j['verdict'] if j['verdict'] in c else 'unsure'
            c[v] += 1
            if v in c['teams']:
                c['teams'][v].append(int(k.rsplit(':', 1)[1]))
    return c


PUBLIC_FIELDS = ('id', 'format', 'author', 'title', 'subhead', 'newsSection', 'pressColor', 'body', 'tags', 'place', 'postedAt', 'editedAt', 'photoTakenAt', 'imageId', 'extraImages',
                 'slides', 'scenes', 'shortEdit', 'quote', 'stats', 'poll', 'music', 'comments', 'commentCount', 'likes', 'views', 'thumbTpl', 'thumbTitle', 'thumbImageId', 'status')


def order_key(pid):
    """판별 화면에서 운영실 자료와 조 게시물이 섞이도록 모두에게 같은 무작위 순서를 준다."""
    return int(uuid.uuid5(uuid.NAMESPACE_URL, pid).hex[:8], 16)


def public_post(p, team, admin=False):
    """보는 사람(조)에 맞게 게시글을 잘라서 보낸다.
    공개 전에는 어느 조가 언제 만들었는지, 운영실 자료인지를 숨긴다. 그래야 "조 게시물은 다 가짜"가 티 나지 않는다."""
    reveal = post_revealed(p) if not p.get('seed') else DB['phase'] == 'reveal'
    own = bool(team) and p['team'] == team
    out = {k: p.get(k) for k in PUBLIC_FIELDS}
    out['order'] = order_key(p['id'])
    if own:
        out['mine'] = True
        out['secret'] = p.get('secret')
        out['note'] = p.get('note') or ''
        out['aiGenerated'] = p.get('aiGenerated')
    if p.get('seed'):
        out['seed'] = True
        if p.get('seedKey') in ('s-ticket','s-wait','s-choco','t-popup','t-fog','t-ferry-late'):
            out['exampleVideo'] = p['seedKey'][2:]
        if admin or reveal or (team and judgment_key(p['id'], team) in DB['judgments']):
            sec = p.get('secret') or {}   # 연습: 판정하자마자 해설 + 어디서 들통나는지(기준)·쓴 수법까지 열림
            out['answer'] = dict(p.get('answer') or {}, tactic=sec.get('tactic') or '', criterion=sec.get('clueCriterion') or '')
    if admin or reveal:
        out.update(seed=bool(p.get('seed')), team=p['team'], secret=p.get('secret'), answer=p.get('answer'),
                   aiGenerated=p.get('aiGenerated'), aiPrompt=p.get('aiPrompt'), counts=verdict_counts(p['id']))
    if admin:
        out.update(createdAt=p.get('createdAt'), updatedAt=p.get('updatedAt'), seedKey=p.get('seedKey'), note=p.get('note') or '', reviewed=bool(p.get('reviewed')))
    return out


def visible_to(p, team, admin):
    if p['status'] == 'retired':
        return False
    if admin:
        return True
    if team and not p.get('seed') and p['team'] == team:
        return True   # 우리 조 글은 돌려보낸 것도 보인다 (고쳐서 다시 올리려고)
    if p['status'] != 'approved':
        return False
    if p.get('seed'):   # 예시는 그 라운드의 「예시 보기」 때만 (2026-11-09)
        return DB['phase'] == 'read' and p.get('format') == DB.get('round')
    # 다른 조 게시물은 그 라운드의 판별 시간부터 보인다 (만드는 동안 새 글이 뜨면 조 게시물인 게 티 남)
    return post_open(p)


def state_for(team, admin=False):
    posts = [public_post(p, team, admin) for p in DB['posts'] if visible_to(p, team, admin)]
    mine = {}
    if team:
        for k, j in DB['judgments'].items():
            pid, t = k.rsplit(':', 1)
            if int(t) == team:
                mine[pid] = j
    res = {'version': DB['version'], 'phase': DB['phase'], 'round': DB.get('round', ROUNDS[0]), 'rounds': ROUNDS, 'teamCount': DB['teamCount'], 'posts': posts, 'myJudgments': mine,
           'aiQuota': AI_QUOTA, 'aiUsed': DB['aiUsed'].get(str(team), 0) if team else 0,
           'aiEnabled': bool(GEMINI_KEY), 'maxPosts': POSTS_PER_ROUND, 'minPosts': MIN_POSTS_PER_ROUND}
    res.update(classId=DB['classId'], timer=stage_timer().copy(), serverTime=now_ms())
    res['progress'] = round_progress()
    res['covers'] = round_covers()
    if team:
        res['account'] = (DB.get('accounts') or {}).get(str(team))
    if admin:
        res['accounts'] = DB.get('accounts') or {}
    asg = (DB.get('assign') or {}).get(DB.get('round')) or {}
    if team and DB['phase'] in ('make', 'judge', 'reveal'):
        res['assignment'] = asg_view(asg.get(str(team)), DB['round'])
    if team and DB['phase'] == 'make':
        res['album'] = ALBUM
    q = quiz()
    if q and DB['phase'] in ('judge', 'reveal'):
        cur = quiz_current()
        res['quiz'] = {'total': len(q['order']), 'idx': q['idx'], 'open': q['open'], 'revealed': q['revealed'], 'postId': cur['id'] if cur else None,
                       'voted': len(round_progress()['voted']), 'done': q['idx'] >= len(q['order'])}
    if admin or any_revealed() or (q and (q['idx'] > 0 or q['revealed'])):
        res['scores'] = compute_scores()
        res['roundScores'] = compute_scores(DB.get('round'))
    if admin:
        res['writingTeams'] = [int(k) for k, a in asg.items() if a.get('started')]
        res['assignments'] = {k: asg_view(v, DB['round']) for k, v in asg.items()}
    if admin:
        res['judgments'] = DB['judgments']
        res['aiUsedAll'] = DB['aiUsed']
    return res


# ---------- 입력 정리 ----------
def clean_text(v, limit):
    if not isinstance(v, str):
        return ''
    v = v.replace('\r', '').strip()
    return v[:limit]


def clean_team(v):
    try:
        t = int(v)
    except (TypeError, ValueError):
        return None
    return t if 1 <= t <= DB['teamCount'] else None


def clean_image_id(v):
    if isinstance(v, str) and re.fullmatch(r'[a-f0-9]{32}\.(jpg|png|webp)', v) and os.path.exists(os.path.join(UPLOAD_DIR, v)):
        return v
    return None


def clean_quote(q):
    if not isinstance(q, dict):
        return None
    text, who = clean_text(q.get('text'), 200), clean_text(q.get('who'), 40)
    return {'text': text, 'who': who} if text else None


def clean_stats(v):
    out = []
    for item in (v or [])[:3]:
        if isinstance(item, dict):
            label, value = clean_text(item.get('label'), 20), clean_text(item.get('value'), 20)
            if label and value:
                out.append({'label': label, 'value': value})
    return out


def clean_poll(q):
    if not isinstance(q, dict):
        return None
    qq, a, bb = clean_text(q.get('q'), 60), clean_text(q.get('a'), 20), clean_text(q.get('b'), 20)
    return {'q': qq, 'a': a, 'b': bb} if qq and a and bb else None


def sniff_ext(raw):
    if raw[:3] == b'\xff\xd8\xff':
        return 'jpg'
    if raw[:8] == b'\x89PNG\r\n\x1a\n':
        return 'png'
    if raw[:4] == b'RIFF' and raw[8:12] == b'WEBP':
        return 'webp'
    return None


def store_image(raw):
    ext = sniff_ext(raw)
    if not ext:
        raise ValueError('이미지 파일만 올릴 수 있습니다.')
    if len(raw) > MAX_UPLOAD:
        raise ValueError('사진 용량이 너무 큽니다.')
    name = f'{uuid.uuid4().hex}.{ext}'
    with open(os.path.join(UPLOAD_DIR, name), 'wb') as f:
        f.write(raw)
    return name


def decode_data_url(s):
    m = re.match(r'data:image/[a-z+]+;base64,(.*)$', s or '', re.S)
    if not m:
        raise ValueError('사진 형식이 올바르지 않습니다.')
    return base64.b64decode(m.group(1))


# ---------- Gemini ----------
def gemini(model, parts, image=False):
    if not GEMINI_KEY:
        raise RuntimeError('AI 기능이 꺼져 있습니다. 운영자에게 알려 주세요.')
    body = {'contents': [{'role': 'user', 'parts': parts}]}
    if image:
        body['generationConfig'] = {'responseModalities': ['IMAGE']}
    req = urllib.request.Request(
        f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',
        data=json.dumps(body).encode(), method='POST',
        headers={'Content-Type': 'application/json', 'x-goog-api-key': GEMINI_KEY})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        detail = e.read().decode('utf-8', 'replace')[:300]
        raise RuntimeError(f'AI 요청이 실패했습니다 ({e.code}). {detail}')


def gemini_image(prompt, base_image=None):
    parts = [{'text': AI_STYLE + prompt}]
    if base_image:
        path = os.path.join(UPLOAD_DIR, base_image)
        mime = {'jpg': 'image/jpeg', 'png': 'image/png', 'webp': 'image/webp'}[base_image.rsplit('.', 1)[1]]
        with open(path, 'rb') as f:
            parts.append({'inline_data': {'mime_type': mime, 'data': base64.b64encode(f.read()).decode()}})
    res = gemini(IMAGE_MODEL, parts, image=True)
    for c in res.get('candidates', []):
        for part in c.get('content', {}).get('parts', []):
            data = part.get('inlineData') or part.get('inline_data')
            if data and data.get('data'):
                return base64.b64decode(data['data'])
    raise RuntimeError('AI가 이 요청으로는 그림을 만들지 않았습니다. 표현을 바꿔 다시 시도해 주세요.')


def gemini_polish(text, fmt):
    style = {'news': '신문 기사체(~했다, ~로 알려졌다)', 'story': '인스타 스토리 한 줄(짧고 생생하게)',
             'shorts': '쇼츠 설명글 말투(짧고 재미있게, 해시태그 1~2개)'}.get(fmt, '자연스러운 말투')
    prompt = (f'다음 글을 {style}로 다듬어라. 내용(사실 관계, 날짜, 이름)은 바꾸지 말고 문장만 다듬는다. '
              f'초등학생이 읽을 수 있는 쉬운 말로, 5문장 이내. 다듬은 글만 출력한다.\n\n{text}')
    res = gemini(TEXT_MODEL, [{'text': prompt}])
    for c in res.get('candidates', []):
        txt = ''.join(p.get('text', '') for p in c.get('content', {}).get('parts', []))
        if txt.strip():
            return txt.strip()[:1200]
    raise RuntimeError('AI가 글을 다듬지 못했습니다.')


# ---------- HTTP ----------
class Handler(BaseHTTPRequestHandler):
    server_version = 'DorogramServer/1.0'

    def log_message(self, fmt, *args):
        if '/api/ch5/stream' not in (args[0] if args else ''):
            super().log_message(fmt, *args)

    def send_json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def fail(self, msg, code=400):
        self.send_json({'error': msg}, code)

    def read_json(self):
        n = int(self.headers.get('Content-Length') or 0)
        if n > MAX_UPLOAD * 2:
            raise ValueError('요청이 너무 큽니다.')
        return json.loads(self.rfile.read(n) or b'{}')

    def is_admin(self):
        return self.headers.get('X-Admin-Key') == ADMIN_KEY

    # GET
    def do_GET(self):
        u = urlparse(self.path)
        path, qs = u.path, parse_qs(u.query)
        if path == '/api/ch5/state':
            team = clean_team((qs.get('team') or [None])[0])
            with lock:
                return self.send_json(state_for(team))
        if path == '/api/ch5/admin/state':
            if not self.is_admin():
                return self.fail('관리자 비밀번호를 확인해 주세요.', 403)
            with lock:
                return self.send_json(state_for(None, admin=True))
        if path == '/api/ch5/stream':
            return self.stream()
        media = re.fullmatch(r'/api/ch5/shorts/media/([a-f0-9]{32})(\.mp4|\.m4a)', path)
        if media:
            return ch5_media.serve(self, ch5_media.folder(DATA_DIR, DB['classId']), *media.groups())
        m = re.fullmatch(r'/api/ch5/img/([a-f0-9]{32}\.(jpg|png|webp))', path)
        if m:
            return self.send_file(os.path.join(UPLOAD_DIR, m.group(1)), cache=True)
        if SERVE_STATIC and not path.startswith('/api/'):
            return self.send_static(path)
        self.fail('없는 주소입니다.', 404)

    def stream(self):
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Accel-Buffering', 'no')
        self.end_headers()
        q = queue.Queue()
        with listeners_lock:
            listeners.append(q)
        try:
            self.wfile.write(f'data: {json.dumps({"v": DB["version"], "phase": DB["phase"]})}\n\n'.encode())
            self.wfile.flush()
            while True:
                try:
                    msg = q.get(timeout=20)
                    self.wfile.write(f'data: {msg}\n\n'.encode())
                except queue.Empty:
                    self.wfile.write(b': ping\n\n')
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            pass
        finally:
            with listeners_lock:
                if q in listeners:
                    listeners.remove(q)

    def send_file(self, fp, cache=False):
        if not os.path.isfile(fp):
            return self.fail('파일이 없습니다.', 404)
        ext = fp.rsplit('.', 1)[-1].lower()
        ctype = {'html': 'text/html; charset=utf-8', 'js': 'text/javascript; charset=utf-8', 'css': 'text/css',
                 'png': 'image/png', 'jpg': 'image/jpeg', 'jpeg': 'image/jpeg', 'webp': 'image/webp',
                 'svg': 'image/svg+xml', 'txt': 'text/plain; charset=utf-8', 'json': 'application/json',
                 'mp3': 'audio/mpeg', 'mp4': 'video/mp4', 'pdf': 'application/pdf'}.get(ext, 'application/octet-stream')
        if ext == 'mp4':
            return ch5_media.serve_file(self, Path(fp), ctype, 'no-store')
        with open(fp, 'rb') as f:
            data = f.read()
        self.send_response(200)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'public, max-age=31536000, immutable' if cache else 'no-store')
        self.end_headers()
        self.wfile.write(data)

    def send_static(self, path):
        rel = unquote(path).lstrip('/')
        if rel == '' or rel.endswith('/'):
            rel += 'index.html'
        fp = os.path.normpath(os.path.join(ROOT, rel))
        base = os.path.basename(fp)
        if (not fp.startswith(ROOT) or os.sep + 'server' + os.sep in fp or base.startswith('.')
                or base.rsplit('.', 1)[-1].lower() in ('pem', 'py', 'ps1', 'sh', 'md')):
            return self.fail('없는 주소입니다.', 404)
        if os.path.isdir(fp):
            fp = os.path.join(fp, 'index.html')
        self.send_file(fp)

    # POST
    def do_POST(self):
        path = urlparse(self.path).path
        try:
            body = self.read_json()
        except (ValueError, json.JSONDecodeError):
            return self.fail('요청 형식이 올바르지 않습니다.')
        routes = {
            '/api/ch5/shorts/start': self.short_upload, '/api/ch5/shorts/chunk': self.short_upload,
            '/api/ch5/shorts/finish': self.short_upload, '/api/ch5/shorts/status': self.short_upload,
            '/api/ch5/writing': self.writing, '/api/ch5/admin/timer': self.admin_timer, '/api/ch5/account': self.account,
            '/api/ch5/upload': self.upload, '/api/ch5/posts': self.save_post, '/api/ch5/judge': self.judge,
            '/api/ch5/ai/image': self.ai_image, '/api/ch5/ai/polish': self.ai_polish,
            '/api/ch5/admin/phase': self.admin_phase, '/api/ch5/admin/moderate': self.admin_moderate,
            '/api/ch5/admin/reset': self.admin_reset, '/api/ch5/admin/delete': self.admin_delete, '/api/ch5/admin/settings': self.admin_settings,
            '/api/ch5/admin/delete-team-posts': self.admin_delete_team_posts, '/api/ch5/posts/delete': self.delete_own_post,
            '/api/ch5/admin/quiz': self.admin_quiz, '/api/ch5/admin/reassign': self.admin_reassign,
        }
        fn = routes.get(path)
        if not fn:
            return self.fail('없는 주소입니다.', 404)
        if path.startswith('/api/ch5/admin/') and not self.is_admin():
            return self.fail('관리자 비밀번호를 확인해 주세요.', 403)
        try:
            fn(body)
        except ValueError as e:
            self.fail(str(e))
        except RuntimeError as e:
            self.fail(str(e), 502)

    def writing(self, b):
        with lock:
            team = clean_team(b.get('team'))
            a = DB.get('assign', {}).get(DB['round'], {}).get(str(team))
            if (not a or DB['phase'] != 'make' or b.get('classId') != DB['classId']
                    or b.get('round') != DB['round'] or b.get('assignment') != (a.get('assignmentId') or a.get('topicId'))):
                raise ValueError('우리 조의 현재 주제를 다시 확인해 주세요.')
            if not a.get('started'):
                a['started'] = True
                save_and_broadcast()
            self.send_json({'ok': True})

    def admin_timer(self, b):
        with lock:
            t = stage_timer()
            if b.get('step') != t['step'] or b.get('classId') != DB['classId']:
                raise ValueError('수업 단계가 바뀌었습니다.')
            now = now_ms()
            remaining = t['left'] if t['left'] is not None else max(0, t['end'] - now)
            action = b.get('action')
            if action == 'add':
                if t['left'] is None:
                    t['end'] = now + remaining + 180000
                else:
                    t['left'] = remaining + 180000
            elif action == 'pause':
                t['left'] = remaining
            elif action == 'resume':
                t.update(end=now + remaining, left=None)
            elif action == 'reset':
                t.update(end=now + STAGE_MINUTES[DB['phase']] * 60000, left=None)
            else:
                raise ValueError('타이머 동작을 확인해 주세요.')
            save_and_broadcast()
            self.send_json({'ok': True})

    def upload(self, b):
        if not clean_team(b.get('team')):
            raise ValueError('조를 먼저 골라 주세요.')
        name = store_image(decode_data_url(b.get('dataUrl')))
        self.send_json({'imageId': name})

    def short_upload(self, b):
        with lock:
            team = clean_team(b.get('team'))
            fmt = DB['round']
            a = DB.get('assign', {}).get(fmt, {}).get(str(team)) or {}
            assignment = a.get('assignmentId') or a.get('topicId')
            if not team or not assignment or fmt not in ('shorts','story') or DB['phase'] != 'make' or b.get('classId') != DB['classId'] or assignment != b.get('assignment'):
                raise ValueError('이번 라운드 만들기 화면에서 다시 시도해 주세요.')
            base = ch5_media.folder(DATA_DIR, DB['classId'])
        action = urlparse(self.path).path.rsplit('/', 1)[1]
        key = b.get('id')
        if action == 'start':
            key = ch5_media.begin(base, team, assignment, b.get('kind'), b.get('size'))
            return self.send_json({'id': key, 'chunkSize': ch5_media.CHUNK})
        if action == 'chunk':
            raw = b.get('data')
            if not isinstance(raw, str) or len(raw) > ch5_media.CHUNK*4//3+4 or type(b.get('offset')) is not int:
                raise ValueError('업로드 조각을 확인해 주세요.')
            return self.send_json({'offset': ch5_media.append(base,key,team,assignment,b['offset'],base64.b64decode(raw,validate=True))})
        state = ch5_media.job(base,key,team,assignment,UPLOAD_DIR,start=action=='finish')
        self.send_json(state)

    def account(self, b):
        """조가 처음 들어올 때 만드는 게시 계정. 그 조의 글은 모두 이 이름으로 올라간다."""
        team = clean_team(b.get('team'))
        if not team:
            raise ValueError('조를 먼저 골라 주세요.')
        name = re.sub(r'\s+', ' ', clean_text(b.get('name'), 12))
        handle = clean_text(b.get('handle'), 20).lstrip('@').lower()
        if len(name) < 2:
            raise ValueError('계정 이름을 두 글자 이상 써 주세요.')
        if not re.fullmatch(r'[a-z0-9_.]{3,20}', handle):
            raise ValueError('아이디는 영어 소문자, 숫자, _ 로 3~20자를 써 주세요.')
        if handle in RESERVED_HANDLES:
            raise ValueError('이미 있는 계정의 아이디예요. 다른 아이디를 써 주세요.')
        with lock:
            accounts = DB.setdefault('accounts', {})
            for t, a in accounts.items():
                if t != str(team) and (a.get('handle') == handle or a.get('name') == name):
                    raise ValueError('다른 조가 먼저 쓴 이름이에요. 다른 이름을 써 주세요.')
            # 가입 날짜는 계정을 처음 만든 달(한국 시각). 이름을 다시 정해도 처음 날짜를 둔다 (2026-12-04 사용자)
            import datetime
            joined = (accounts.get(str(team)) or {}).get('joined') or (datetime.datetime.utcnow() + datetime.timedelta(hours=9)).strftime('%Y.%m')
            accounts[str(team)] = {'name': name, 'handle': handle, 'joined': joined}
            save_and_broadcast()
            self.send_json({'account': accounts[str(team)]})

    def save_post(self, b):
        team = clean_team(b.get('team'))
        if not team:
            raise ValueError('조를 먼저 골라 주세요.')
        fmt = b.get('format')
        if fmt not in FORMATS:
            raise ValueError('게시글 형식을 골라 주세요.')
        secret = b.get('secret') or {}
        a = b.get('author') or {}
        post = {
            'format': fmt,
            'author': {'name': clean_text(a.get('name'), 30), 'handle': clean_text(a.get('handle'), 30),
                       'kind': a.get('kind') if a.get('kind') in AUTHOR_KINDS else 'person', 'verified': False,
                       'joined': clean_text(a.get('joined'), 20), 'followers': clean_text(a.get('followers'), 12),
                       'posts': clean_text(a.get('posts'), 10), 'bio': clean_text(a.get('bio'), 80),
                       'color': clean_text(a.get('color'), 12), 'reporter': clean_text(a.get('reporter'), 20),
                       # 기사 지면에 찍히는 신문 이름. 조가 고르거나 직접 쓴다 (2026-12-04 사용자)
                       'press': re.sub(r'\s+', ' ', clean_text(a.get('press'), 12)) if fmt == 'news' else ''},
            'subhead': clean_text(b.get('subhead'), 120),
            'quote': clean_quote(b.get('quote')),
            'stats': clean_stats(b.get('stats')),
            'poll': clean_poll(b.get('poll')),
            'music': clean_text(b.get('music'), 40),
            'commentCount': clean_text(b.get('commentCount'), 10),
            'extraImages': [x for x in [clean_image_id(v) for v in (b.get('extraImages') or [])[:MAX_EXTRA_IMAGES]] if x],
            'likes': clean_text(b.get('likes'), 10),
            'views': clean_text(b.get('views'), 10),
            'thumbTpl': b.get('thumbTpl') if b.get('thumbTpl') in THUMB_TPLS else 'auto',
            'thumbTitle': clean_text(b.get('thumbTitle'), 60),
            'thumbImageId': clean_image_id(b.get('thumbImageId')),
            'title': clean_text(b.get('title'), 80),
            'body': clean_text(b.get('body'), 1200),
            'tags': clean_text(b.get('tags'), 80),
            'place': clean_text(b.get('place'), 40),
            'postedAt': clean_text(b.get('postedAt'), 20),
            'photoTakenAt': clean_text(b.get('photoTakenAt'), 20),
            'imageId': clean_image_id(b.get('imageId')),
            'secret': {'truth': 'fake', 'tactic': clean_text(secret.get('tactic'), 30),
                       'clue': clean_text(secret.get('clue'), 300), 'clueCriterion': 'cross',
                       'clueKind': clean_text(secret.get('clueKind'), 40), 'fact': clean_text(secret.get('fact'), 300),
                       'event': clean_text(secret.get('event'), 120), 'topicId': '', 'topicTitle': ''},   # 2026-11-10: 지어낸 사건(가짜) 또는 진짜 사건, 근거·어긋난 기록부 문서, 이유
        }
        if fmt == 'news':
            if 'newsSection' in b:
                post['newsSection'] = b['newsSection'] if b['newsSection'] in NEWS_SECTIONS else '사회'
            if 'pressColor' in b:
                color = clean_text(b['pressColor'], 12)
                post['pressColor'] = color if re.fullmatch(r'#[0-9a-fA-F]{6}', color) else ''
        acct = (DB.get('accounts') or {}).get(str(team))
        if acct:   # 조가 만든 계정으로 올린다 (2026-12-04 사용자)
            post['author'].update(name=acct['name'], handle='@' + acct['handle'], kind='person', reporter='')
        if fmt == 'story' and isinstance(b.get('slides'), list) and b['slides']:
            slides = []
            for slide in b['slides']:
                if not isinstance(slide, dict):
                    raise ValueError('스토리 장을 다시 확인해 주세요.')
                text = clean_text(slide.get('text'), 1200)
                image = clean_image_id(slide.get('imageId'))
                if text or image:
                    slides.append({'text': text, 'imageId': image})
            body = '\n\n'.join(s['text'] for s in slides if s['text'])
            if len(body) > 1200 or len(slides) > 400:
                raise ValueError('스토리 글은 모두 합쳐 1,200자까지 쓸 수 있어요.')
            post.update(slides=slides, body=body)
            if slides:
                post['imageId'] = slides[0]['imageId']
                post['extraImages'] = list(dict.fromkeys(s['imageId'] for s in slides[1:] if s['imageId']))
        if not post['body'] and not post['title'] and not (fmt in ('shorts','story') and isinstance(b.get('shortEdit'),dict) and b['shortEdit'].get('clips')):
            raise ValueError('제목이나 본문을 써 주세요.')
        if not post['secret']['fact']:
            raise ValueError('자료실 기록부 문서를 골라 주세요.')
        if not post['secret']['clue']:
            raise ValueError('왜 진짜인지(또는 어디가 거짓인지) 한 줄 적어 주세요.')
        with lock:
            asg = ((DB.get('assign') or {}).get(DB.get('round')) or {}).get(str(team))
            if not asg:
                raise ValueError('아직 이 조에 배정된 주제가 없습니다. 관리자가 만들기 단계를 열어야 합니다.')
            if b.get('classId') and (b['classId'] != DB['classId'] or b.get('assignment') != (asg.get('assignmentId') or asg.get('topicId'))):
                raise ValueError('조의 주제가 바뀌었습니다. 현재 미션을 확인해 주세요.')
            asg = asg_view(asg, DB['round'])
            post['secret'].update(truth=asg['truth'], topicId=asg.get('topicId', ''), topicTitle=asg.get('title', ''))
            if DB['phase'] != 'make':
                raise ValueError('지금은 게시글을 만드는 시간이 아닙니다.')
            if fmt != DB.get('round'):
                raise ValueError('이번 라운드는 ' + {'news': '뉴스', 'story': '스토리', 'shorts': '쇼츠'}[DB.get('round', 'news')] + '만 만들 수 있습니다.')
            if fmt in ('shorts','story') and 'shortEdit' in b:
                post['shortEdit'] = ch5_media.cutlist(ch5_media.folder(DATA_DIR,DB['classId']), b['shortEdit'], team, asg.get('assignmentId') or asg.get('topicId'))
                clips = (post['shortEdit'] or {}).get('clips', [])
                if clips and not post['thumbImageId']:
                    post['thumbImageId'] = clips[0]['poster']
            pid = b.get('id')
            if pid:
                old = find_post(pid)
                if not old or old['team'] != team:
                    raise ValueError('고칠 수 없는 게시글입니다.')
                ai_meta = {k: old.get(k) for k in ('aiGenerated', 'aiPrompt')}
                if post['imageId'] != old.get('imageId'):
                    ai_meta = self.image_meta(post['imageId'])
                old.update(post, **ai_meta, updatedAt=now_ms(), status='approved' if old.get('status') == 'returned' else old.get('status', 'approved'), note='', reviewed=False)   # 돌려보낸 글을 고쳐 올리면 다시 올라감 (검토도 다시)
                saved = old
            else:
                active = [p for p in DB['posts'] if p['team'] == team and p['format'] == fmt]
                if len(active) >= POSTS_PER_ROUND:
                    raise ValueError(f'이번 라운드 게시글은 조마다 {POSTS_PER_ROUND}개까지 올릴 수 있습니다. 올린 글을 고치거나 지우고 다시 올려 주세요.')
                saved = dict(post, id='p' + uuid.uuid4().hex[:10], team=team, status='approved', note='',
                             createdAt=now_ms(), **self.image_meta(post['imageId']))
                DB['posts'].append(saved)
            save_and_broadcast()
            self.send_json({'post': public_post(saved, team)})

    def image_meta(self, image_id):
        meta = DB.get('aiImages', {}).get(image_id) if image_id else None
        return {'aiGenerated': bool(meta), 'aiPrompt': meta.get('prompt') if meta else None}

    def judge(self, b):
        team = clean_team(b.get('team'))
        if not team:
            raise ValueError('조를 먼저 골라 주세요.')
        verdict, criterion = b.get('verdict'), b.get('criterion')
        if verdict not in ('real', 'fake'):
            raise ValueError('진짜인지 가짜인지 골라 주세요.')
        with lock:
            p = find_post(b.get('postId'))
            if not p or p['status'] != 'approved':
                raise ValueError('판별할 수 없는 게시글입니다.')
            if p['team'] == team:
                raise ValueError('우리 조 게시글은 판별하지 않습니다.')
            if p.get('seed'):
                if DB['phase'] != 'read' or p.get('format') != DB.get('round'):
                    raise ValueError('예시는 예시 보기 시간에만 골라 볼 수 있습니다.')
            else:
                q, cur = quiz(), quiz_current()
                if DB['phase'] != 'judge' or not q or not cur or cur['id'] != p['id']:
                    raise ValueError('지금 화면에 나온 문제만 판별할 수 있습니다.')
                if not q['open']:
                    raise ValueError('이 문제는 마감됐습니다. 다음 문제를 기다려 주세요.')
            key = judgment_key(p['id'], team)
            if key in DB['judgments']:
                return self.send_json({'ok': True, 'alreadySubmitted': True})
            DB['judgments'][key] = {
                'verdict': verdict, 'criterion': 'cross',
                'reason': clean_text(b.get('reason'), 160), 'doc': clean_text(b.get('doc'), 120), 'at': now_ms()}
            save_and_broadcast()
            self.send_json({'ok': True, 'post': public_post(p, team)})

    def ai_image(self, b):
        team = clean_team(b.get('team'))
        if not team:
            raise ValueError('조를 먼저 골라 주세요.')
        prompt = clean_text(b.get('prompt'), 300)
        if len(prompt) < 4:
            raise ValueError('어떤 그림을 만들지 조금 더 자세히 써 주세요.')
        bad = [w for w in BLOCKED_WORDS if w in prompt]
        if bad:
            raise ValueError(f'"{bad[0]}" 같은 표현은 쓸 수 없습니다. 다른 말로 바꿔 주세요.')
        base = clean_image_id(b.get('baseImageId'))
        with lock:
            if DB['phase'] != 'make':
                raise ValueError('지금은 게시글을 만드는 시간이 아닙니다.')
            used = DB['aiUsed'].get(str(team), 0)
            if used >= AI_QUOTA:
                raise ValueError(f'AI 이미지는 조마다 {AI_QUOTA}번까지 만들 수 있습니다.')
            DB['aiUsed'][str(team)] = used + 1   # 실패해도 한 번 쓴 것으로 센다(연타 방지). 실패 시 아래에서 되돌림.
        try:
            raw = gemini_image(prompt, base)
        except RuntimeError:
            with lock:
                DB['aiUsed'][str(team)] = max(0, DB['aiUsed'].get(str(team), 1) - 1)
            raise
        name = store_image(raw)
        with lock:
            DB.setdefault('aiImages', {})[name] = {'team': team, 'prompt': prompt, 'base': base, 'at': now_ms()}
            save_and_broadcast()
            self.send_json({'imageId': name, 'aiUsed': DB['aiUsed'][str(team)], 'aiQuota': AI_QUOTA})

    def ai_polish(self, b):
        if not clean_team(b.get('team')):
            raise ValueError('조를 먼저 골라 주세요.')
        text = clean_text(b.get('text'), 1200)
        if len(text) < 5:
            raise ValueError('다듬을 글을 먼저 써 주세요.')
        fmt = b.get('format') if b.get('format') in FORMATS else 'news'
        self.send_json({'text': gemini_polish(text, fmt)})

    def admin_phase(self, b):
        if b.get('phase') not in PHASES:
            raise ValueError('없는 단계입니다.')
        if b.get('round') is not None and b.get('round') not in ROUNDS:
            raise ValueError('없는 라운드입니다.')
        with lock:
            DB['phase'] = b['phase']
            if b.get('round'):
                DB['round'] = b['round']
            if DB['phase'] == 'make':
                ensure_assignment()
                refresh_unstarted_topics()
            if DB['phase'] == 'judge' and not quiz():
                quiz_start()
            save_and_broadcast()
            self.send_json({'phase': DB['phase'], 'round': DB['round']})

    def admin_quiz(self, b):
        """관리자: 판별 퀴즈 진행. start(게임 시작) · close(마감·정답 공개) · next(다음 문제) · prev(이전 문제 다시) · reopen(마감 취소)."""
        act = b.get('action')
        with lock:
            if act == 'start':
                if not quiz_posts():
                    raise ValueError('이번 라운드에 올라온 조 게시물이 없습니다.')
                DB['phase'] = 'judge'
                quiz_start()
            else:
                q = quiz()
                if not q:
                    raise ValueError('진행 중인 판별이 없습니다. 먼저 판별을 시작하세요.')
                if act == 'close':
                    q['open'] = False; q['revealed'] = True
                elif act == 'reopen':
                    q['open'] = True; q['revealed'] = False
                elif act == 'next':
                    if q['idx'] < len(q['order']) - 1:
                        q['idx'] += 1; q['open'] = True; q['revealed'] = False
                    else:
                        q['idx'] = len(q['order']); q['open'] = False; q['revealed'] = True
                        DB['phase'] = 'reveal'
                elif act == 'prev':
                    if q['idx'] > 0:
                        q['idx'] -= 1; q['open'] = False; q['revealed'] = True
                        if DB['phase'] == 'reveal':
                            DB['phase'] = 'judge'
                else:
                    raise ValueError('없는 동작입니다.')
            save_and_broadcast()
            self.send_json({'phase': DB['phase'], 'quiz': quiz()})

    def admin_reassign(self, b):
        """관리자: 한 조의 배정을 다시 뽑는다(진짜/가짜는 그대로, 주제만 바꿈). 글을 올리기 전에만."""
        with lock:
            team = clean_team(b.get('team'))
            if not team:
                raise ValueError('없는 조입니다.')
            ensure_assignment()
            asg = DB['assign'][DB['round']]
            cur = asg.get(str(team))
            if not cur:
                raise ValueError('없는 조입니다.')
            if any(p for p in quiz_posts() if p['team'] == team):
                raise ValueError('이미 글을 올린 조는 바꿀 수 없습니다.')
            # 다른 조가 이번 라운드에 맡은 주제는 뽑지 않는다 (2026-12-04 사용자: 조끼리 주제가 겹치면 안 됨)
            pool = unused_topics(DB['round'], cur['truth'], asg)
            if not pool:
                raise ValueError('남은 주제가 없습니다. 다른 조가 모두 쓰고 있습니다.')
            t = random.choice(pool)
            cur.pop('started', None)
            cur.update(topic_fields(t), assignmentId=uuid.uuid4().hex)
            save_and_broadcast()
            self.send_json({'assignment': cur})

    def admin_moderate(self, b):
        action = b.get('action')
        if action not in ('hide', 'show', 'return', 'pass', 'unpass'):
            raise ValueError('없는 동작입니다.')
        with lock:
            p = find_post(b.get('postId'))
            if not p:
                raise ValueError('없는 게시글입니다.')
            if p.get('seed') and action in ('return', 'pass', 'unpass'):
                raise ValueError('예시에는 쓸 수 없는 동작입니다.')
            if action in ('pass', 'unpass'):   # 관리자 검토 표시 (진행판의 「검토 끝」). 글 상태는 그대로
                p['reviewed'] = action == 'pass'
            else:
                p['status'] = {'hide': 'hidden', 'show': 'approved', 'return': 'returned'}[action]
                p['note'] = clean_text(b.get('note'), 120)
                if action == 'return':
                    p['reviewed'] = False
            save_and_broadcast()
            self.send_json({'ok': True})

    def delete_own_post(self, b):
        """아이들: 만들기 단계에서 우리 조 게시물 지우기."""
        team = clean_team(b.get('team'))
        if not team:
            raise ValueError('조를 먼저 골라 주세요.')
        with lock:
            if DB['phase'] != 'make':
                raise ValueError('게시물은 만들기 시간에만 지울 수 있습니다.')
            p = find_post(b.get('postId'))
            if not p or p.get('seed') or p['team'] != team or p.get('format') != DB.get('round'):
                raise ValueError('지울 수 없는 게시물입니다.')
            remove_posts([p])
            save_and_broadcast()
            self.send_json({'ok': True})

    def admin_delete(self, b):
        """운영자: 조 게시물 하나 완전히 삭제(사진 파일 포함). 운영실 자료는 숨기기만 가능."""
        with lock:
            p = find_post(b.get('postId'))
            if not p:
                raise ValueError('없는 게시글입니다.')
            if p.get('seed'):
                raise ValueError('운영실 자료는 지울 수 없습니다. 숨기기를 써 주세요.')
            remove_posts([p])
            save_and_broadcast()
            self.send_json({'ok': True})

    def admin_delete_team_posts(self, b):
        """운영자: 조 게시물 전부 삭제(판별 기록도 함께). 운영실 자료·단계·AI 사용 횟수는 그대로."""
        if b.get('confirm') != 'DELETE':
            raise ValueError('확인 문구가 필요합니다.')
        with lock:
            targets = [p for p in DB['posts'] if not p.get('seed')]
            if b.get('team'):
                t = clean_team(b.get('team'))
                targets = [p for p in targets if p['team'] == t]
            remove_posts(targets)
            save_and_broadcast()
            self.send_json({'ok': True, 'deleted': len(targets)})

    def admin_settings(self, b):
        """참여하는 조 수를 바꾼다. 잠시 빠진 조의 글과 배정도 보관한다."""
        try:
            n = int(b.get('teamCount'))
        except (TypeError, ValueError):
            raise ValueError('조 수를 숫자로 보내 주세요.')
        if not 2 <= n <= MAX_TEAM_COUNT:
            raise ValueError(f'조 수는 2에서 {MAX_TEAM_COUNT} 사이여야 합니다.')
        with lock:
            if DB['phase'] == 'make':
                ensure_assignment(n)
            DB['teamCount'] = n
            save_and_broadcast()
            self.send_json({'teamCount': n})

    def admin_reset(self, b):
        global DB
        if b.get('confirm') != 'RESET':
            raise ValueError('확인 문구가 필요합니다.')
        with lock:
            version, n = DB['version'], DB['teamCount']
            DB = fresh_db()
            DB['version'] = version
            DB['teamCount'] = n
            DB['assign'] = {}
            DB['quiz'] = None
            save_and_broadcast()
            self.send_json({'ok': True})


def main():
    global DB
    DB = read_db()
    added = DB['phase'] == 'make' and ensure_assignment()
    topics_changed = DB['phase'] == 'make' and refresh_unstarted_topics()
    if sync_examples(DB) or topics_changed or added or not DB.get('classId') or not (DB.get('timer') or {}).get('stageId'):
        DB.setdefault('classId', uuid.uuid4().hex)
        save_and_broadcast()
    load_album()
    srv =ThreadingHTTPServer((HOST, PORT), Handler)
    srv.daemon_threads = True
    print(f'도로그램 서버: http://{HOST}:{PORT}/chapter05/feed.html  (운영자: /chapter05/feed-admin.html)')
    print(f'AI 이미지: {"켜짐 (" + IMAGE_MODEL + ")" if GEMINI_KEY else "꺼짐 (GEMINI_API_KEY 없음)"}')
    srv.serve_forever()


if __name__ == '__main__':
    main()
