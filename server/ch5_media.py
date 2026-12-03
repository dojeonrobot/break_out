"""도로그램 쇼츠 원본. 수업별 저장, 조별 업로드, MP4/AAC 정규화 및 구간 재생."""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import threading
import time
import uuid

LIMIT = 96 * 1024 * 1024
CHUNK = 512 * 1024
MAX_LENGTH = 60
TRACKS = {'', 'bounce', 'walk', 'mystery'}
# 한 번에 한 파일만 변환해 다른 조의 수업 요청을 처리할 여유를 남긴다.
encoder = threading.BoundedSemaphore(1)
uploads_lock = threading.RLock()
jobs = set()


def folder(data, classroom):
    if not isinstance(classroom, str) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,80}', classroom):
        raise ValueError('수업을 다시 열어 주세요.')
    return Path(data) / 'shorts-media' / classroom


def media_key(key):
    if not isinstance(key, str) or not re.fullmatch(r'[a-f0-9]{32}', key):
        raise ValueError('영상 파일을 찾을 수 없어요.')
    return key


def meta(base, key):
    p = base / (media_key(key) + '.json')
    if not p.is_file():
        raise ValueError('영상 파일을 찾을 수 없어요.')
    return json.loads(p.read_text(encoding='utf8'))


def put_meta(base, key, record):
    p = base / (key + '.tmp')
    p.write_text(json.dumps(record), encoding='utf8')
    os.replace(p, base / (key + '.json'))


def begin(base, team, assignment, kind, size):
    if kind not in ('video', 'audio') or type(size) is not int or not 0 < size <= LIMIT:
        raise ValueError('96MB 이하의 영상이나 음악 파일을 골라 주세요.')
    base.mkdir(parents=True, exist_ok=True)
    with uploads_lock:
        reserved = 0
        for p in base.glob('*.json'):
            m = meta(base, p.stem)
            if not m.get('ready') and time.time() - p.stat().st_mtime > 86400:
                (base / (p.stem + '.part')).unlink(missing_ok=True)
                p.unlink(missing_ok=True)
            elif m['team'] == team:
                reserved += m['bytes']
        if reserved + size > 384 * 1024 * 1024 or shutil.disk_usage(base).free < size + 256 * 1024 * 1024:
            raise ValueError('저장 공간이 부족해요. 더 짧은 영상을 골라 주세요.')
        key = uuid.uuid4().hex
        (base / (key + '.part')).touch()
        put_meta(base, key, dict(team=team, assignment=assignment, kind=kind, bytes=size, ready=False))
    return key


def owned(base, key, team, assignment):
    m = meta(base, key)
    if m['team'] != team or m['assignment'] != assignment:
        raise ValueError('우리 조가 이번 주제에 올린 파일을 골라 주세요.')
    return m


def append(base, key, team, assignment, offset, data):
    with uploads_lock:
        m = owned(base, key, team, assignment)
        p = base / (key + '.part')
        if m['ready'] or not 0 < len(data) <= CHUNK or offset < 0 or offset + len(data) > m['bytes']:
            raise ValueError('업로드 크기를 확인해 주세요.')
        with p.open('r+b') as f:
            end = f.seek(0, 2)
            if end == offset:
                f.write(data)
            elif end >= offset + len(data):
                f.seek(offset)
                if f.read(len(data)) != data:
                    raise ValueError('파일이 달라졌어요. 다시 골라 주세요.')
            else:
                raise ValueError('업로드 순서가 바뀌었어요. 다시 시도해 주세요.')
        return offset + len(data)


def ff(args, timeout=110):
    try:
        return subprocess.run(args, capture_output=True, check=True, timeout=timeout).stdout
    except (OSError, subprocess.SubprocessError) as e:
        raise ValueError('파일을 읽지 못했어요. 재생되는 영상이나 음악을 다시 골라 주세요.') from e


def finish(base, key, team, assignment, imgdir):
    with encoder:
        m = owned(base, key, team, assignment)
        if m['ready']:
            return m
        src = base / (key + '.part')
        if src.stat().st_size != m['bytes']:
            raise ValueError('업로드가 끝난 뒤 다시 눌러 주세요.')
        data = json.loads(ff(['ffprobe','-v','error','-protocol_whitelist','file,pipe','-format_whitelist','mov,matroska,webm,mp3,wav,ogg,aac,flac','-show_format','-show_streams','-of','json',str(src)], 15))
        video = m['kind'] == 'video'
        streams = [s for s in data.get('streams',[]) if s.get('codec_type') == ('video' if video else 'audio') and not s.get('disposition',{}).get('attached_pic')]
        if not streams or (video and int(streams[0]['width'])*int(streams[0]['height']) > 34000000):
            raise ValueError('영상이나 음악이 들어 있는 파일을 골라 주세요.')
        try:
            length = float(data['format']['duration'])
        except (KeyError,ValueError):
            length = 0  # 브라우저 촬영 WebM에는 전체 길이가 없을 수 있다.
        if length > 181:
            raise ValueError('원본은 3분 이내로 골라 주세요.')
        ext = '.mp4' if video else '.m4a'
        dst = base / (key + ext)
        args = ['ffmpeg','-v','error','-nostdin','-y','-protocol_whitelist','file,pipe','-format_whitelist','mov,matroska,webm,mp3,wav,ogg,aac,flac','-threads','2','-i',str(src),'-t','181','-map_metadata','-1']
        if video:
            args += ['-map','0:v:0','-map','0:a:0?','-vf',"scale=w='min(960,iw)':h='min(960,ih)':force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1",'-r','25','-c:v','libx264','-preset','veryfast','-threads','2','-crf','24','-maxrate','2200k','-bufsize','4400k','-pix_fmt','yuv420p']
        else:
            args += ['-vn','-map','0:a:0']
        try:
            ff(args+['-c:a','aac','-b:a','96k','-ar','44100','-movflags','+faststart',str(dst)],180)
            length = float(ff(['ffprobe','-v','error','-show_entries','format=duration','-of','default=nw=1:nk=1',str(dst)],15))
            if not .15 <= length <= 180.5:
                raise ValueError('0.2초 이상, 3분 이내의 파일을 골라 주세요.')
            if video:
                jpg = ff(['ffmpeg','-v','error','-ss',str(min(.15,length/2)),'-i',str(dst),'-frames:v','1','-vf','scale=360:-2','-f','image2pipe','-vcodec','mjpeg','pipe:1'],20)
                if jpg:
                    poster = hashlib.md5(jpg).hexdigest()+'.jpg'
                    (Path(imgdir)/poster).write_bytes(jpg)
                    m['poster'] = poster
            m.update(ready=True, duration=round(length,3), bytes=dst.stat().st_size)
            with uploads_lock:
                put_meta(base,key,m)
                src.unlink(missing_ok=True)
        except Exception:
            dst.unlink(missing_ok=True)
            raise
        return m


def job(base, key, team, assignment, imgdir, start):
    def convert():
        try:
            finish(base,key,team,assignment,imgdir)
        except Exception as exc:
            with uploads_lock:
                m = meta(base,key)
                m['error'] = str(exc) if isinstance(exc,ValueError) else '파일을 변환하지 못했어요.'
                m['bytes'] = 0
                put_meta(base,key,m)
                (base/(key+'.part')).unlink(missing_ok=True)
        finally:
            with uploads_lock: jobs.discard((base,key))
    with uploads_lock:
        m = owned(base,key,team,assignment)
        if m.get('error'): raise ValueError(m['error'])
        if m['ready']:
            return dict(ready=True,id=key,duration=m['duration'],poster=m.get('poster'))
        if start and (base,key) not in jobs:
            if (base/(key+'.part')).stat().st_size != m['bytes']:
                raise ValueError('파일 업로드가 끝나지 않았어요.')
            jobs.add((base,key))
            threading.Thread(target=convert,daemon=True).start()
        return {'ready':False,'processing':(base,key) in jobs}


def remove_ready(base, key):
    with uploads_lock:
        if (base,key) in jobs or not (base/(key+'.json')).is_file():
            return
        m=meta(base,key)
        if m.get('ready'):
            (base/(key+('.mp4' if m['kind']=='video' else '.m4a'))).unlink(missing_ok=True)
            (base/(key+'.json')).unlink(missing_ok=True)


def number(value, low, high):
    if type(value) not in (int,float) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError('장면 시간과 음량을 확인해 주세요.')
    return round(value,3)


def cutlist(base, raw, team, assignment):
    if not raw:
        return None
    if not isinstance(raw,dict) or not isinstance(raw.get('clips'),list) or len(raw['clips']) > 24:
        raise ValueError('한 게시물에 24장면까지 만들 수 있어요.')
    clips = []
    for c in raw['clips']:
        if not isinstance(c,dict):
            raise ValueError('영상 장면을 확인해 주세요.')
        m = owned(base,c.get('id'),team,assignment)
        if not m['ready'] or m['kind'] != 'video':
            raise ValueError('업로드가 끝난 영상을 골라 주세요.')
        a=number(c.get('start'),0,m['duration']); b=number(c.get('end'),0,m['duration'])
        if b-a < .14:
            raise ValueError('각 장면은 0.2초 이상 남겨 주세요.')
        clips.append(dict(id=c['id'],start=a,end=b,duration=m['duration'],poster=m.get('poster'),caption=str(c.get('caption') or '')[:120],name=str(c.get('name') or '')[:60]))
    if sum(c['end']-c['start'] for c in clips) > MAX_LENGTH+.01:
        raise ValueError('편집한 영상은 60초 이내로 잘라 주세요.')
    bgm=raw.get('bgm','')
    if not isinstance(bgm,str):
        raise ValueError('배경음악을 다시 골라 주세요.')
    if bgm not in TRACKS:
        m=owned(base,bgm,team,assignment)
        if not m['ready'] or m['kind']!='audio':
            raise ValueError('배경음악 파일을 다시 골라 주세요.')
    return dict(clips=clips,bgm=bgm,voice=number(raw.get('voice',1),0,1),volume=number(raw.get('volume',.22),0,1),musicName=str(raw.get('musicName') or '')[:60])


def serve(handler, base, key, ext):
    path=base/(key+ext)
    if not path.is_file() or not (base/(key+'.json')).is_file() or not meta(base,key)['ready']:
        return handler.fail('파일을 찾을 수 없어요.',404)
    return serve_file(handler, path, 'video/mp4' if ext=='.mp4' else 'audio/mp4', 'private, max-age=86400')


def serve_file(handler, path, content_type, cache_control):
    size=path.stat().st_size
    start,end=0,size-1
    header=handler.headers.get('Range')
    if header:
        match=re.fullmatch(r'bytes=(\d{0,20})-(\d{0,20})',header)
        if match and any(match.groups()):
            a,b=match.groups()
            start=int(a) if a else max(0,size-int(b))
            end=min(int(b),size-1) if a and b else size-1
        else:
            start=size
        if start>end or start>=size:
            handler.send_response(416);handler.send_header('Content-Range',f'bytes */{size}');handler.end_headers();return
    handler.send_response(206 if header else 200)
    handler.send_header('Content-Type',content_type)
    handler.send_header('Accept-Ranges','bytes')
    handler.send_header('Content-Length',str(end-start+1))
    if header:handler.send_header('Content-Range',f'bytes {start}-{end}/{size}')
    handler.send_header('Cache-Control',cache_control)
    handler.end_headers()
    with path.open('rb') as f:
        f.seek(start);remaining=end-start+1
        while remaining:
            block=f.read(min(remaining,65536))
            if not block: break
            try: handler.wfile.write(block)
            except (BrokenPipeError,ConnectionResetError): break
            remaining-=len(block)
