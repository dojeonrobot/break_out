# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 프로젝트 개요

DOROLAND Break Out Adventure — 교육용 방탈출 웹 애플리케이션. 빌드 도구, 패키지 매니저, 테스트 프레임워크가 없는 순수 정적 사이트다 (HTML/CSS/Vanilla JS, Tailwind CDN). https://breakout.doroedu.co.kr 에서 서빙 중이며 카카오 클라우드 서버(nginx)에 배포되어 있다.

## 실행 및 배포

- **로컬 실행**: 빌드 없이 `index.html`을 브라우저에서 직접 열면 됨. Chapter 02는 웹캠·Web Serial API를 사용하므로 Chrome/Edge 필요.
- **배포**: `.\scripts\deploy.ps1 -Message "커밋 메시지"` 실행 (PowerShell). 스크립트가 git 커밋+push → tar 압축 → scp 업로드 → 서버의 `/home/ubuntu/breakout/` 에 압축 해제 → 캐시버스팅 → 주요 URL 200 검증까지 수행한다. `-Message` 생략 시 날짜 기반 기본 메시지로 커밋된다. SSH 키는 `C:\Users\pc\Documents\PW\hy_key.pem`. 상세 절차는 `docs/deploy.md` 참고.
- `bak/`, `config/`, `scripts/`, `docs/` 는 배포에서 제외됨 (로컬 관리용).

## 입장 비밀번호 관문 (2026-10-30, nginx 쿠키)

- `/chapter0N/` 아래 전부(HTML·그림·영상·스캔)와 챕터 5 API(`/api/void/`, `/api/ch5/`)는 쿠키 `doro_chN`이 맞아야 내려간다. 허브(`/`)와 `/gate.html`만 열려 있다. 챕터 페이지 코드에는 관문이 없다(로컬·file: 로 열면 그대로 동작).
- 비밀번호 값은 **이 저장소 어디에도 적지 않는다**(저장소가 공개라서; 2026-10-30 보안 점검). 담당자가 따로 보관한다. 서버에는 `config/nginx-breakout.conf`의 `map`에 `sha256("doroland-gate:N:비밀번호")` 해시로만 있다. 바꾸려면 해시를 다시 만들어(파일 머리의 python 한 줄, getpass로 입력) map을 고치고 서버에 `sudo nginx -t && sudo systemctl reload nginx`.
- 흐름: 쿠키가 맞을 때만 `root`가 실제 폴더(`/home/ubuntu/gateroot/ok` → `/home/ubuntu/breakout` 심볼릭 링크)가 되고, 아니면 `@gateN`이 `302 /gate.html?ch=N&next=원래주소`(없음) 또는 `...&bad=1`(틀림, 관문이 쿠키를 지우고 오류를 보임)로 보낸다. 쿠키가 없거나 틀린 요청은 IP당 분당 20회(+10)로 제한(429), 관리자 API(`/api/*/admin/`)는 분당 30회(+20). 관문·허브 모달 모두 입력값을 같은 식으로 해시해 쿠키(Path=/, 180일, SameSite=Lax, Secure)에 넣고 원래 주소로 보낸다. 한 기기는 한 번만 입력한다.
- 서버 파일: `/etc/nginx/sites-enabled/breakout`(certbot 줄이 더 있음), `/etc/nginx/snippets/breakout-headers.conf`(= `config/nginx-snippet-breakout-headers.conf`, nosniff·Referrer-Policy·HSTS; `add_header`는 상속이 끊겨 location마다 include). `map_hash_bucket_size 128`이 없으면 nginx -t가 실패한다.
- 챕터 4 안의 NFC 잠금 화면과 챕터 1 정답 보기는 게임 요소라 그대로다(값은 각 페이지 상단 데이터).

## 캐시 버스팅 (중요)

배포 시 `scripts/cache-bust.sh`가 **서버에서** 모든 HTML/CSS 내 정적 자산 참조(`.css`, `.js`, `.png`, `.mp3` 등)에 `?v=타임스탬프`를 자동으로 붙인다. 로컬 소스에는 쿼리스트링을 직접 쓰지 말 것 — 배포 파이프라인이 처리한다. nginx는 HTML을 no-cache, CSS/JS/이미지/오디오를 1년 immutable로 캐싱한다 (`config/nginx-breakout.conf`).

## 구조

- `index.html` — 메인 대시보드 (챕터 선택 허브). 카드 버튼은 모두 「입장하기」 하나이고, 활동이 둘 이상인 챕터는 활동 선택 창(`#activityModal`)이 뜬 뒤 비밀번호 창으로 넘어간다(2026-12-23 사용자 결정, 활동이 계속 늘어날 예정). 활동을 늘릴 때는 스크립트의 `chapterData[N].activities`에 한 줄(name·icon·url)만 추가한다. 각 챕터는 독립된 폴더로, 챕터 간 공유 코드 없음.
- `chapter01/` — 도트매트릭스 암호 해독. 로직은 `js/app.js`에 분리되어 있고, 미션/힌트 데이터(비밀번호, 이미지 경로)가 파일 상단 `missions` 배열에 정의됨.
- `chapter01/linetracer.html` — 사파리 라인트레이서 매뉴얼 페이지(챕터 1의 두 번째 진입로, 허브의 `chapterData[1].activities`). 구성은 ① 연결 및 코드 업로드(`#setup`: USB 첫 업로드 → 자동차 Wi-Fi 접속 → 무선 업로드) ② 대시보드 확인 방법(`#dashboard`: 번호 달린 캡처 `images/linetracer/dashboard.png` + 로그 읽는 법 + 점검 순서) ③ 센서 및 속도 튜닝(`#tuning`: 시뮬레이터 → 속도 조정 → 코드 수정 방법) → 문제 해결 → 완주 기록 순이며, 외부 매뉴얼 링크 없는 단일 공식 매뉴얼이다. 화면 문구에서 기기는 "로봇"이 아니라 "사파리 자동차"로 부른다. 대시보드 캡처는 zip의 `dashboard.h`를 가짜 SSE 서버로 띄워 찍은 것이라 대시보드 디자인을 바꾸면 다시 찍어야 한다. 로봇 Wi-Fi 정보는 파일 상단 `ROBOT`(`Safari-Linetracer-00` / `linetracer00` / `192.168.4.1`), 링크는 `LINKS`, 센서 패턴별 모터 값은 `PATTERNS`에 있다. 스케치는 `chapter01/files/safari_linetracer.zip`(펌웨어 v0.1.0)으로 직접 서빙하며 모든 값은 이 코드 기준. 스케치를 바꾸면 zip과 페이지 값을 함께 맞출 것. zip 안의 `dashboard.h`(192.168.4.1에서 뜨는 로봇 대시보드 HTML)는 원본에서 스타일·표시 문구·색상 값만 바꾼 도로랜드 디자인이고 제작자 표기는 `© 2026 DORO Inc.`로 정리했다. 요소 id와 `/events` 처리 로직은 원본 그대로이므로 수정 시에도 유지할 것(로봇엔 인터넷이 없어 외부 CDN·폰트 사용 불가, 이미지는 base64). 맨 아래 **완주 기록**(`#record`)은 스톱워치 + 팀별 최고 기록 순위표로, 기록은 그 기기 브라우저의 localStorage(`doroland-linetracer-records-v1`)에만 저장된다(로봇 Wi-Fi엔 인터넷이 없어 서버 저장 없음). 기기 간 공유는 안 되므로 기록은 한 대(강사 PC)에서 받고 CSV로 내보낸다.
- `chapter02/` — AI 이상감지 (진범찾기). TensorFlow.js + Teachable Machine 웹캠 분류, Web Serial API로 Arduino 연동 — Chrome/Edge 필요. AI 모델 교체 시 `index.html` 내 Teachable Machine 모델 URL 변경.
- `chapter03/` — 머지큐브 속 비밀 (`index.html` + `styles.css`). 퍼즐 정답·일기장 비밀번호·그림 경로가 `index.html` 스크립트 상단 데이터 영역에, 색 변수는 `styles.css` 상단 `:root`에 있음(밤하늘 남색 바탕, 얼음색 큐브, 호박색 강조). **진행은 새로고침·탭 재실행에도 남는다**(localStorage `doro_ch3_v1_*`). 다음 팀으로 넘길 때는 관리자 모드의 「처음부터」로 지운다. **관리자 모드**는 오른쪽 위 톱니 버튼에서 코드(`index.html` 데이터 영역의 `ADMIN_CODE`)를 넣으면 켜지고 탭을 닫으면 꺼진다: 문제 창마다 정답과 「건너뛰기」가 뜨고(직접 입력도 그대로 됨), 패널에서 기억별 「여기까지 바로 완료」를 누를 수 있다. PC·가로 태블릿(폭 981px 이상, 높이 600px 이상)에서는 스크롤 없이 한 화면이다. 정답을 맞힌 순간 `markSolved()`가 저장하고, 창을 닫은 뒤 `celebrate()`가 기억 복원 연출(`playMemoryFx`) → 조각 반영 → 네 개째면 큐브 해방 연출(`playLiberation`)과 완료 웹툰 순으로 진행한다. 효과음은 WebAudio 합성이라 파일이 없다. 일기장·웹툰 그림은 JPEG(`images/diary/DiaryN.jpg`, 긴 변 2400px)이며 원본 PNG는 git 이력(0e0d811 이전)에 있다. 큐브(`.cube`, `.cube-wrap`)에는 `filter`·`opacity`를 걸지 말 것(3D가 납작해진다).
- `chapter03/mission.html` — 시그널 브레이크 미션 뽑기. **시그널 브레이크 화면(`chapter03/index.html`) 위쪽 「미션 뽑기」 버튼이 이 페이지를 `mission.html#embed`로 화면 가득 겹쳐 띄운다**(iframe, 처음 누를 때 한 번 불러옴, 2026-11-11 사용자 결정: 미션 뽑기는 시그널 브레이크 활동의 일부라 허브에서 따로 두지 않는다). 겹쳐 열렸을 때는 메인 링크 대신 「닫기」가 보이고 `postMessage('doro-mission-close')`로 닫힌다. 주소로 직접 열면 예전처럼 단독 페이지로 동작한다. **열 때마다 비밀번호를 묻는다**(운영자만 열게, 값은 스크립트 상단 `MISSION_PASSWORD`; 겹쳐 열 때는 부모가 `doro-mission-lock`을 보내 다시 잠근다). 상/중/하 난이도 탭을 누르고 카드를 고르면 미션이 공개된다. 미션 목록은 스크립트 상단 `DEFAULT_MISSIONS`에 `{name, desc}` 형태로 있고(`name`=크게, `desc`=그 아래 작게), 이 값을 고치면 **`MISSION_VERSION`도 1 올려야** 이미 localStorage에 저장된 기기에 반영된다. 같은 블록의 `DECK_SIZE`(기본 12)는 화면에 까는 카드 수로, 미션이 그보다 적으면 같은 미션을 복제해 항상 그 장수를 채운다(미션 3개 → 4장씩 12장). 12로 딱 안 나뉘면 남는 장수를 매번 다른 미션에 얹어 편중을 막는다. 미션은 각자 `id`로 구분되므로 **제목이 같은 미션을 여러 개 둬도 된다**(중 난이도가 그 예). 미션에 사진(`img`)을 붙이면 뽑혔을 때 설명 옆에 크게 뜬다 — 설정 화면에서 올리면 긴 변 900px·JPEG 0.75로 줄여 localStorage에 담고(아이폰 HEIC는 `heic2any`를 CDN에서 **그때만** 지연 로드해 JPEG로 변환),  코드에 박으려면 `chapter03/images/missions/`에 파일을 넣고 `img: 'images/missions/파일명.jpg'` 경로를 적는다(용량 걱정 없이 모든 기기에 적용됨). 상 난이도는 매번 바뀌는 유행 챌린지를 넣기로 해서 기본값이 비어 있고, 비면 카드 대신 "미션을 추가해주세요" 안내가 뜬다. 카드 크기·열 수는 `layoutDeck()`이 화면 크기와 미션 개수로 계산하므로 그리드 클래스를 직접 손대지 말 것.
- `chapter03/gap.html` — 기억의 틈(머지큐브 접속 QR 두 개를 크게 띄우는 화면, 챕터 3의 두 번째 진입로). 허브 활동 선택 창의 두 번째 버튼으로 열린다(`chapterData[3].activities`). QR 그림은 `chapter03/images/qr/gap-1.png`(첫번째), `gap-2.png`(두번째)이고 원본은 공유 드라이브 `Chpt3. 잊혀진 시간 속으로/기억의 틈 QR.pptx`. 접속 주소가 바뀌면 같은 이름으로 덮어쓴다. 스타일은 `styles.css`의 `.gap-*`. 배경(별·가운데 빛나는 틈·얼음 조각·격자 바닥)은 `gap.html` 안의 캔버스 스크립트가 그리고, 틈은 제목 글 아래에서 시작한다. QR을 누르면 제자리에서 화면 가운데로 커진다(`openZoom`/`closeZoom`). QR 판이 떠다니므로 Playwright 클릭은 `force=True`.
- `chapter04/` — 트레이스 브레이크 / 도로랜드 데이터 분석기 (단일 대형 `index.html`, CSS·데이터 모두 인라인). 진입 비밀번호 `0101`, 출입증 코드(예: `J-088`)와 출입기록 표 데이터가 `index.html` 스크립트 상단에 정의됨. 기밀 기록실 인증코드는 `VAULT_UNLOCK_CODES`에 자료별로 따로 있고(출입증 대조 파일 `PQUDJ`, 직원 휴가 캘린더 `CAFLY`), 입력창이 대문자 영숫자로 강제 변환한 뒤 비교하므로 **코드는 대문자로 적을 것**. 전체 해금용 `all` 코드는 `null`로 꺼져 있다. 캐릭터 사원증은 `images/chars/<영문명>.png`(썸네일)과 `images/chars/large/`(확대 라이트박스용) 두 벌을 파일명으로 매칭하므로 교체 시 두 곳 모두 같은 이름으로 넣을 것. **엔딩 영상**은 `chapter04/ending.mp4`(1920×1080, 약 62초, 좌우 검은 여백이 원본에 박혀 있음). 다섯 단서를 모두 맞혀 기밀 파일이 열렸을 때만 나타나는 **엔딩 영상 보기** 버튼으로 재생되며, 극장 오버레이(`#endingStage`)가 기밀 파일 위에 뜨고 재생이 끝나면 THE END 카드(`#esEndCard`)가 나온다. 영상 교체 시 `ending.mp4` 이름을 유지할 것 — 한글·공백 파일명은 배포 경로에서 깨질 수 있어 ASCII로 통일했다. `data/`의 CSV는 출제 원본 참고용이며 앱이 런타임에 읽지는 않음 — 수치를 고치려면 `index.html` 내장 데이터를 함께 수정해야 한다. `chapter04/bak/`에는 인쇄 소품(`print/`), 고해상도 캐릭터 원본(`src/`), 구버전 HTML·분리 CSS(`html/`)가 있고 git·배포 모두에서 제외된다 (원본 출처: 공유 드라이브 `DOROLAND\Chpt4. 구름 너머의 진실\Trace Break`).
- `chapter05/` — 챕터 5 「코덱스의 선택」, 허브 활동 선택 창의 버튼 둘(`chapterData[5].activities`). 상세는 `docs/chapter05.md`.
  - `index.html` + `scans/` — 「보이드의 기록」 3D 디지털 트윈(ERICA 캠퍼스 / 도로랜드 섬). 원본 빌드 도구는 `C:\Users\dlgus\erica-twin`(template.html을 고치고 build.py 결과를 덮어씀, 앞뒤의 아티팩트 껍데기는 유지). 스캔 데이터는 gzip+base64 `.splat.txt`. 학생 캠퍼스 기록은 **Scaniverse 촬영 → 공유 링크 복사 → 카드에 붙여넣기 → 제출**로 수집한다. 섬 기록은 현장에서 「기록 찍기」로 별도 저장한다. 최신 학생 활동·완료 기준·기록 수는 `docs/chapter05_activities.md`, 대사는 `docs/chapter05_script.md`, 변경 이력은 `docs/chapter05.md`를 따른다. **대본을 구현할 때는** 대본에 적힌 운영 규칙(대기·잠금·순서 등)을 하나씩 `docs/chapter05.md`의 날짜별 사용자 결정과 먼저 대조하고, 충돌하면 구현하지 말고 사용자에게 묻는다(대본이 옛 규칙을 그대로 들고 있을 수 있다). 새 대사가 장면에 대해 말하는 사실(무너짐·멈춤·정전·사라짐)은 장면에서 그대로 보여야 하며, 전원 복구 같은 상태 변화 뒤에도 맞는지 확인한다. 조별 제출·사진 세트 저장·운영자 초기화는 `server/ch5_void_server.py`(포트 8096, `/api/void/*`, systemd `config/voidrecord.service`, 서버 폴더 `/home/ubuntu/voidrecord`)가 담당하며 도로그램 서버와 별개다.
  - `feed.html`(학생) / `feed-admin.html`(운영자, 비밀번호는 서버 `.env`의 `CH5_ADMIN_KEY`; 미설정이면 서버가 시작할 때 임시 값을 로그에 찍는다) / `feed-config.js`(미션 카드·사실 카드·확인 기준·단계 문구) — 「도로그램」 가짜뉴스 피드. **이 챕터만 서버가 필요하다**: `server/ch5_feed_server.py`(Python 표준 라이브러리, SSE 실시간, `/api/ch5/*`). 운영실 자료(정답 포함)는 `server/ch5_seed.json`, 사진은 `server/seed_images/`(`ch5_make_seed_images.py`로 생성). 게시물 형식은 스토리·쇼츠·기사 3종(조마다 1개씩, 서버가 형식별 1개 제한), 아이들이 올릴 때 진짜/가짜를 직접 정하고 승인 없이 바로 올라가며, 예제(seed)는 살펴보기 단계에서 판정하면 바로 해설이 열리고 점수에서 제외되며, 정답 공개 전에는 API가 작성 조·운영실 자료 여부·작성 시각을 내려주지 않는다(조 게시물이 티 나지 않게). AI 이미지·문장 다듬기는 서버에서 Gemini 호출(`GEMINI_API_KEY`).
  - `server/`는 배포 tar에서 제외되며(웹 루트에 .py가 올라가지 않게), 서버에는 `/home/ubuntu/dorogram/`에 따로 두고 systemd(`config/dorogram.service`) + nginx `location /api/ch5/`(`config/nginx-breakout.conf`)로 붙인다. 로컬 확인은 `python server/ch5_feed_server.py` 후 `http://localhost:8095/chapter05/feed.html`.
- 주의: `docs/guide.md`는 chapter02와 chapter03의 내용이 서로 뒤바뀌어 기술되어 있음 (실제: ch02=AI 이상감지, ch03=머지큐브). 챕터 내용은 코드를 기준으로 판단할 것.
- `bak/` — 원본 백업 (gitignore됨, 수정 금지, 잘못 고쳤을 때 복구용).

## 수정 시 관례

- 이미지/오디오는 같은 파일명으로 덮어쓰면 코드 수정 없이 반영되는 구조다. 교체 시 파일명을 유지할 것.
- 게임 정답·비밀번호·힌트 값은 각 챕터 HTML/JS 상단의 데이터 영역에 모여 있음 — 로직이 아니라 데이터를 수정.
- 수정 후 해당 HTML을 브라우저에서 열어 확인하고 배포. 편집 가이드 상세는 `docs/guide.md` 참고.
